"""Deterministic intent and entity extraction. Parsing never executes a write."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from difflib import SequenceMatcher
import re
import sqlite3

from app.intelligence_vocabulary import INTELLIGENCE_INTENTS, PATTERNS as INTELLIGENCE_PATTERNS
from app.voice_numbers import CONNECTORS, Number, contains, extract_numbers, fixed, normalize_voice, phrases
from app.voice_vocabulary import (
    CANCEL, CATEGORIES, CONFIRM, CURRENCY, ENGLISH, MORE, NEW_BILL, OTHER_PACKS, PAYMENTS,
    PRODUCT_VARIANTS, TAMIL_PACKS, TODAY, UNITS,
)

LOCALES = ("ta-IN", "en-IN", "ml-IN", "te-IN", "kn-IN", "hi-IN")
MEASURE = {"kg": ("weight", 1000), "g": ("weight", 1), "l": ("volume", 1000), "ml": ("volume", 1)}
DISCRETE_GROUPS = {"pack": {"pack", "pouch", "bag"}, "pcs": {"pcs"}, "box": {"box"}}
LEARN_COMMAND = re.compile(
    r"^(?:call|nickname|remember|பெயர் வை|பெயர் வைக்கவும்|വിളിക്കൂ|పేరు పెట్టు|ಹೆಸರು ಇಡು|नाम रखो)\s+(.+?)[,;]\s*(.+)$",
    re.IGNORECASE,
)
DATE_PATTERN = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")


@dataclass(frozen=True)
class ProductRef:
    id: int
    name: str
    unit: str


@dataclass(frozen=True)
class Mention:
    start: int
    end: int
    choices: tuple[ProductRef, ...]
    quantity: Decimal | None = None
    unit: str | None = None
    quality: str = "exact"


@dataclass
class Command:
    intent: str
    locale: str
    original: str
    normalized: str
    mentions: list[Mention]
    quantity: Decimal | None = None
    unit: str | None = None
    amount_paise: int | None = None
    payment: str | None = None
    category: str | None = None
    description: str | None = None
    purchase_date: str | None = None
    missing: list[str] = field(default_factory=list)
    ambiguity: str | None = None
    confirmation_required: bool = False
    add_more: bool = False


class Catalogue:
    def __init__(self) -> None:
        self.entries: dict[tuple[str, ...], dict[int, tuple[int, ProductRef]]] = {}

    def add(self, name: str, product: ProductRef, precedence: int) -> None:
        key = tuple(normalize_voice(name).split())
        if not key:
            return
        self.entries.setdefault(key, {})
        previous, _ = self.entries[key].get(product.id, (999, product))
        if precedence < previous:
            self.entries[key][product.id] = (precedence, product)

    def find(self, tokens: tuple[str, ...]) -> list[Mention]:
        mentions = []
        index = 0
        while index < len(tokens):
            for end in range(min(len(tokens), index + 12), index, -1):
                entry = self.entries.get(tokens[index:end])
                if not entry:
                    continue
                values = sorted(entry.values(), key=lambda pair: (pair[0], pair[1].id))
                # Exact catalogue names take precedence. Multiple matching aliases remain explicit choices.
                matches = [p for priority, p in values if priority == 0] or [p for _, p in values]
                mentions.append(Mention(index, end, tuple(matches), quality="ambiguous" if len(matches) > 1 else "exact"))
                index = end
                break
            else:
                index += 1
        return mentions

    def suggest(self, tokens: tuple[str, ...]) -> tuple[ProductRef, ...]:
        # Suggestions are never taken as a confirmed product and are limited to a few close spellings.
        candidate = " ".join(tokens)
        if len(candidate) < 4 or len(candidate) > 45 or len(tokens) > 3:
            return ()
        scores: dict[int, tuple[float, ProductRef]] = {}
        for name, products in self.entries.items():
            label = " ".join(name)
            if not label or candidate[0] != label[0] or abs(len(candidate) - len(label)) > 3:
                continue
            closeness = SequenceMatcher(None, candidate, label, autojunk=False).ratio()
            if closeness < 0.83:
                continue
            for product_id, (_, product) in products.items():
                if product_id not in scores or closeness > scores[product_id][0]:
                    scores[product_id] = (closeness, product)
        return tuple(p for _, p in sorted(scores.values(), key=lambda match: (-match[0], match[1].id))[:3])


def load_catalogue(conn: sqlite3.Connection, shop: int) -> Catalogue:
    catalogue = Catalogue()
    products: dict[int, ProductRef] = {}
    for row in conn.execute(
        """SELECT p.id, p.name, p.unit, i.display_name
           FROM shop_inventory i JOIN catalog_products p ON p.id = i.product_id
           WHERE i.shop_id = ? AND i.archived_at IS NULL""", (shop,),
    ):
        product = ProductRef(row["id"], row["display_name"] or row["name"], row["unit"])
        products[product.id] = product
        catalogue.add(product.name, product, 0)
        if row["display_name"] is None and row["name"] in PRODUCT_VARIANTS:
            for alias in PRODUCT_VARIANTS[row["name"]].split("|"):
                catalogue.add(alias, product, 1)
    for row in conn.execute(
        """SELECT a.product_id, a.shop_id, a.alias FROM product_aliases a
           JOIN shop_inventory i ON i.product_id = a.product_id AND i.shop_id = ?
           WHERE i.archived_at IS NULL AND (a.shop_id = ? OR (a.shop_id IS NULL AND i.display_name IS NULL))""",
        (shop, shop),
    ):
        catalogue.add(row["alias"], products[row["product_id"]], 2 if row["shop_id"] else 1)
    return catalogue


def matching_values(tokens: tuple[str, ...], vocabulary: dict[str, str]) -> list[str]:
    return [key for key, group in vocabulary.items() if contains(tokens, group)]


def detect_intent(tokens: tuple[str, ...], language: str, in_bill: bool, has_quantity: bool) -> str:
    packs = (ENGLISH, *TAMIL_PACKS.values()) if language == "ta" else (ENGLISH, OTHER_PACKS.get(language, {}))
    present = {key for pack in packs for key, values in pack.items() if contains(tokens, values)}
    if contains(tokens, NEW_BILL):
        return "NEW_BILL"
    for pack in (INTELLIGENCE_PATTERNS["en"], INTELLIGENCE_PATTERNS.get(language, {})):
        if pack and contains(tokens, pack["GET_NEAR_EXPIRY"]):
            return "GET_NEAR_EXPIRY"
        for intent, group in pack.items():
            if contains(tokens, group):
                return intent
    for kind in ("HELP", "LIST_ALIASES", "GET_TRANSACTION_HISTORY", "GET_MONEY_SUMMARY", "CHECK_LOW_STOCK", "GET_NEAR_EXPIRY"):
        if kind in present:
            return kind
    if "RECORD_EXPENSE" in present and has_quantity:
        return "RECORD_EXPENSE"
    if "RECORD_INCOME" in present and (has_quantity or "GET_TODAY_SALES" not in present):
        return "RECORD_INCOME"
    if "CREATE_BILL" in present and contains(tokens, "விற்பனை பதிவு"):
        return "CREATE_BILL"
    for kind in ("GET_TODAY_SALES", "GET_TODAY_EXPENSES", "RECORD_EXPENSE", "ADD_STOCK",
                 "REMOVE_BILL_ITEM", "UPDATE_BILL_QUANTITY", "CREATE_BILL"):
        if kind in present:
            return kind
    if "ADD_BILL_ITEM" in present or contains(tokens, MORE) and in_bill:
        return "ADD_BILL_ITEM" if in_bill else "ADD_STOCK"
    if "CHECK_STOCK" in present:
        return "CHECK_STOCK"
    return "UNKNOWN"


def unit_spans(tokens: tuple[str, ...]) -> list[tuple[int, int, str]]:
    matches = []
    for code, words in UNITS.items():
        for phrase in phrases(words):
            for index in range(len(tokens) - len(phrase) + 1):
                if tokens[index:index + len(phrase)] == phrase:
                    matches.append((index, index + len(phrase), code))
    return matches


def between(start: int, end: int, item: Mention) -> tuple[int, int]:
    if end <= item.start:
        return end, item.start
    return item.end, start


def entities(
    tokens: tuple[str, ...], found: list[Mention], numbers: list[Number],
) -> tuple[list[Mention], bool, bool]:
    units = unit_spans(tokens)

    def nearest(start: int, end: int) -> int | None:
        scores = []
        for index, item in enumerate(found):
            left, right = between(start, end, item)
            gap = tokens[left:right]
            if not gap and start < item.end and end > item.start:
                continue
            if len(gap) > 5 or "|" in gap:
                continue
            scores.append((len(gap), start >= item.end, index))
        return min(scores)[2] if scores else None

    quantities: dict[int, list[Decimal]] = {}
    unresolved = False
    for number in numbers:
        if any(number.start < m.end and number.end > m.start for m in found):
            continue
        index = nearest(number.start, number.end)
        if index is None:
            unresolved = True
        else:
            quantities.setdefault(index, []).append(number.value)
    for index, item in enumerate(found):
        if index not in quantities and item.start and tokens[item.start - 1] in {"a", "an"}:
            quantities[index] = [Decimal(1)]

    by_item: dict[int, set[str]] = {}
    for start, end, unit in units:
        index = nearest(start, end)
        if index is not None:
            by_item.setdefault(index, set()).add(unit)
    ambiguous = any(len(values) > 1 for values in (*quantities.values(), *by_item.values()))
    return [
        Mention(item.start, item.end, item.choices,
                quantities[index][0] if quantities.get(index) else None,
                next(iter(by_item[index])) if by_item.get(index) else None,
                item.quality)
        for index, item in enumerate(found)
    ], unresolved, ambiguous


def parse_command(text: str, locale: str, catalogue: Catalogue | None = None, *, in_bill: bool = False) -> Command:
    normalized = normalize_voice(text)
    tokens = tuple(word for word in normalize_voice(DATE_PATTERN.sub(" ", text)).split() if word not in {"please", "kindly"})
    catalogue = catalogue or Catalogue()
    found = catalogue.find(tokens)
    numbers = extract_numbers(tokens)
    intent = detect_intent(tokens, locale[:2], in_bill, bool(numbers))
    learn = LEARN_COMMAND.fullmatch(text.strip().rstrip(".।"))
    if learn:
        product_name, description = learn.groups()
        name_tokens = tuple(normalize_voice(product_name).split())
        found = [entry for entry in catalogue.find(name_tokens) if entry.start == 0 and entry.end == len(name_tokens)]
        if not found and (suggestions := catalogue.suggest(name_tokens)):
            found = [Mention(0, len(name_tokens), suggestions, quality="suggested")]
        intent = "LEARN_ALIAS"
    else:
        description = None
        if tuple(word for word in tokens if word != "|") in phrases(CONFIRM):
            intent = "CONFIRM_ACTION"
        elif contains(tokens, CANCEL) and intent not in INTELLIGENCE_INTENTS:
            named_removal = in_bill and found and (
                (tokens and tokens[0] in {"no", "without"}) or tokens[-1:] in phrases(CANCEL)
                or tokens[-2:] in phrases(CANCEL)
            )
            intent = "REMOVE_BILL_ITEM" if named_removal and not contains(tokens, "cancel|கேன்சல்|never|don't|dont|मत") else "CANCEL_ACTION"
    mentions, unresolved, ambiguous = entities(tokens, found, numbers) if not learn else (found, False, False)
    payments = matching_values(tokens, PAYMENTS)
    categories = matching_values(tokens, CATEGORIES)
    units = matching_values(tokens, UNITS)
    value = numbers[0].value if len(numbers) == 1 else None
    if intent == "RECORD_INCOME":
        purpose = re.search(r"\bfor\s+(.+)$", text, re.IGNORECASE)
        description = purpose.group(1).strip(" .।") if purpose else None
    purchase = None
    supplied_date = DATE_PATTERN.search(text)
    if supplied_date:
        try:
            purchase = date(*(int(part) for part in supplied_date.groups())).isoformat()
        except ValueError:
            purchase = "invalid"
    elif contains(tokens, TODAY):
        purchase = "today"
    if intent == "UNKNOWN" and not found and (len(payments) == 1 or len(categories) == 1 or purchase):
        intent = "FOLLOW_UP"
    if intent in {"CREATE_BILL", "ADD_STOCK", "CHECK_STOCK"} and not found:
        leftovers = tuple(word for word in tokens if word not in {"|", "check", "stock", "how", "much", "many", "is", "left"})
        suggestions = catalogue.suggest(leftovers)
        if suggestions:
            mentions = [Mention(0, len(tokens), suggestions, quality="suggested")]
    ambiguity = "AMBIGUOUS_PAYMENT" if len(payments) > 1 else (
        "AMBIGUOUS_QUANTITY" if ambiguous and intent in {"CREATE_BILL", "ADD_BILL_ITEM", "ADD_STOCK"} else None
    )
    if contains(tokens, "minus|negative|மைனஸ்|माइनस") and numbers:
        ambiguity = "INVALID_QUANTITY"
    if len(numbers) > 1 and intent == "UPDATE_BILL_QUANTITY":
        ambiguity = "AMBIGUOUS_QUANTITY"
    identified = [mention.choices[0].id for mention in mentions if len(mention.choices) == 1]
    if intent in {"CREATE_BILL", "ADD_BILL_ITEM", "UPDATE_BILL_QUANTITY"} and len(identified) != len(set(identified)):
        ambiguity = "AMBIGUOUS_QUANTITY"
    writes = {"CREATE_BILL", "ADD_BILL_ITEM", "ADD_STOCK", "RECORD_EXPENSE", "RECORD_INCOME", "LEARN_ALIAS"}
    missing = ["product"] if not mentions and intent in {"CREATE_BILL", "ADD_STOCK", "CHECK_STOCK", "LEARN_ALIAS"} else []
    if unresolved and mentions and intent in {"CREATE_BILL", "ADD_BILL_ITEM", "ADD_STOCK"}:
        missing.append("unmatched_item")
    if intent == "CREATE_BILL" and mentions:
        boundaries = [index for index, word in enumerate(tokens) if word in CONNECTORS | {"|"}
                      and not any(number.start <= index < number.end for number in numbers)]
        for left, right in zip([-1, *boundaries], [*boundaries, len(tokens)]):
            part = tokens[left + 1:right]
            if part and boundaries and not any(left < mention.start < right for mention in mentions):
                intro = left == -1 and detect_intent(part, locale[:2], False, False) == "CREATE_BILL"
                if not intro and part not in phrases(CONFIRM) and not matching_values(part, PAYMENTS):
                    if "unmatched_item" not in missing:
                        missing.append("unmatched_item")
    return Command(
        intent, locale, text, normalized, mentions, quantity=value, unit=units[0] if len(units) == 1 else None,
        amount_paise=fixed(value, 2) if value is not None else None,
        payment=payments[0] if len(payments) == 1 else None, category=categories[0] if len(categories) == 1 else None,
        description=description, purchase_date=purchase, missing=missing, ambiguity=ambiguity,
        confirmation_required=intent in writes, add_more=contains(tokens, MORE),
    )


def quantity_for(value: Decimal, supplied: str | None, configured: str) -> int | None:
    if supplied and supplied != configured:
        source, target = MEASURE.get(supplied), MEASURE.get(configured)
        if source and target and source[0] == target[0]:
            value *= Decimal(source[1]) / Decimal(target[1])
        elif configured not in DISCRETE_GROUPS.get(supplied, ()):
            return None
    if configured not in MEASURE and value != value.to_integral_value():
        return None
    return fixed(value, 3)
