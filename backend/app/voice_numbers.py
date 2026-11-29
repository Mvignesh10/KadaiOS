"""Exact parsing for spoken and written shop quantities."""

from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
import re
from unicodedata import category, decimal, normalize

NUMBERS = (
    "zero|பூஜ்ஜியம்|சுழியம்|പൂജ്യം|సున్నా|ಸೊನ್ನೆ|शून्य|जीरो",
    "one|a|an|oru|onnu|ondru|ஒரு|ஒண்ணு|ஒன்னு|ஒன்று|ഒന്ന്|ഒരു|ఒకటి|ఒక|ಒಂದು|एक",
    "two|rendu|randu|irandu|இரண்டு|ரெண்டு|ரண்டு|രണ്ട്|രണ്ടു|రెండు|ಎರಡು|दो",
    "three|moonu|moondru|மூணு|மூன்று|മൂന്ന്|മൂന്നു|మూడు|ಮೂರು|तीन",
    "four|naalu|naangu|நாலு|நாலு|நான்கு|നാല്|നാലു|నాలుగు|ನಾಲ್ಕು|चार",
    "five|anju|anchu|aindhu|அஞ்சு|ஐந்து|അഞ്ച്|അഞ്ചു|ఐదు|ಐದು|पाँच|पांच",
    "six|aaru|ஆறு|ആറ്|ആറു|ఆరు|ಆರು|छह",
    "seven|ezhu|ஏழு|ഏഴ്|ഏഴു|ఏడు|ಏಳು|सात",
    "eight|ettu|எட்டு|എട്ട്|എട്ടു|ఎనిమిది|ಎಂಟು|आठ",
    "nine|onbadhu|ஒன்பது|ഒമ്പത്|ഒൻപത്|తొమ్మిది|ಒಂಬತ್ತು|नौ",
    "ten|pathu|patthu|பத்து|പത്ത്|പത്തു|పది|ಹತ್ತು|दस",
    "eleven|பதினொன்று|പതിനൊന്ന്|పదకొండు|ಹನ್ನೊಂದು|ग्यारह",
    "twelve|பன்னிரண்டு|പന്ത്രണ്ട്|పన్నెండు|ಹನ್ನೆರಡು|बारह",
    "thirteen|பதின்மூன்று|പതിമൂന്ന്|పదమూడు|ಹದಿಮೂರು|तेरह",
    "fourteen|பதினான்கு|പതിനാല്|పద్నాలుగు|ಹದಿನಾಲ್ಕು|चौदह",
    "fifteen|பதினைந்து|പതിനഞ്ച്|పదిహేను|ಹದಿನೈದು|पंद्रह",
    "sixteen|பதினாறு|പതിനാറ്|పదహారు|ಹದಿನಾರು|सोलह",
    "seventeen|பதினேழு|പതിനേഴ്|పదిహేడు|ಹದಿನೇಳು|सत्रह",
    "eighteen|பதினெட்டு|പതിനെട്ട്|పద్దెనిమిది|ಹದಿನೆಂಟು|अठारह",
    "nineteen|பத்தொன்பது|പത്തൊമ്പത്|పందొమ్మిది|ಹತ್ತೊಂಬತ್ತು|उन्नीस",
)
TENS = {
    20: "twenty|இருபது|ഇരുപത്|ఇరవై|ಇಪ್ಪತ್ತು|बीस",
    30: "thirty|முப்பது|മുപ്പത്|ముప్పై|ಮೂವತ್ತು|तीस",
    40: "forty|நாற்பது|നാൽപ്പത്|నలభై|ನಲವತ್ತು|चालीस",
    50: "fifty|ஐம்பது|அம்பது|അമ്പത്|యాభై|ಐವತ್ತು|पचास",
    60: "sixty|அறுபது|അറുപത്|అరవై|ಅರವತ್ತು|साठ",
    70: "seventy|எழுபது|എഴുപത്|డెబ్బై|ಎಪ್ಪತ್ತು|सत्तर",
    80: "eighty|எண்பது|എൺപത്|ఎనభై|ಎಂಬತ್ತು|अस्सी",
    90: "ninety|தொண்ணூறு|തൊണ്ണൂറ്|తొంభై|ತೊಂಬತ್ತು|नब्बे",
}
COMPOUNDS = {
    21: "इक्कीस|இருபத்தொன்று", 25: "पच्चीस|இருபத்தைந்து|ഇരുപത്തഞ്ച്|ఇరవై ఐదు|ಇಪ್ಪತ್ತೈದು",
    50: "അമ്പതു", 75: "पचहत्तर", 100: "நூறு|nooru|നൂറ്|నూరు|ನೂರು|सौ",
    150: "நூத்தம்பது|நூற்றைம்பது|noothambathu|നൂറ്റമ്പത്|डेढ़ सौ",
    200: "இருநூறு|ഇരുനൂറ്", 300: "முந்நூறு|முன்னூறு|മുന്നൂറ്",
    400: "நானூறு|നാനൂറ്", 500: "ஐநூறு|அஞ்சூறு|ainooru|anjooru|അഞ്ഞൂറ്|ఐదువందలు|ಐನೂರು",
    600: "அறுநூறு", 700: "எழுநூறு", 800: "எண்ணூறு", 900: "தொள்ளாயிரம்",
    1000: "ஆயிரம்|aayiram|ആയിരം|వెయ్యి|ಸಾವಿರ|हज़ार|हजार",
}
FRACTIONS = {
    "0.25": "quarter|a quarter|கால்|കാൽ|పావు|ಕಾಲು|पाव",
    "0.5": "half|a half|அரை|ara|arai|പകുതി|അര|అర|ಅರ್ಧ|आधा|आधी",
    "0.75": "three quarters|முக்கால்|മുക്കാൽ|ముప్పావు|ಮುಕ್ಕಾಲು|पौना",
    "1.5": "one and a half|ஒன்றரை|ஒன்னரை|ഒന്നര|ఒకటిన్నర|ಒಂದೂವರೆ|डेढ़",
    "2.5": "two and a half|இரண்டரை|ரெண்டரை|രണ്ടര|రెండున్నర|ಎರಡೂವರೆ|ढाई",
    "3.5": "three and a half|மூன்றரை|மூனரை|മൂന്നര|మూడున్నర|ಮೂರೂವರೆ|साढ़े तीन",
}
HUNDRED = "hundred|hundreds|நூறு|nooru|നൂറ്|നൂறு|వంద|వందలు|ನೂರು|सौ"
THOUSAND = "thousand|thousands|ஆயிரம்|aayiram|ആയിരം|వెయ్యి|వేలు|ಸಾವಿರ|हज़ार|हजार"
JOIN = "and|plus|மற்றும்|உம்|കൂടി|మరియు|ಮತ್ತು|और"
PROSE_ARTICLES = {"a", "an"}
TAMIL_MULTIPLIERS = {"௰": 10, "௱": 100, "௲": 1000}


def normalize_voice(text: str) -> str:
    value = normalize("NFKC", text).casefold().replace("’", "'").replace("−", "-")
    value = "".join(str(decimal(char)) if char.isdecimal() else char for char in value)
    value = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", value)
    value = re.sub(r"(?<=\d)\s*[.]\s*(?=\d)", ".", value)
    pieces = []
    for index, char in enumerate(value):
        kind = category(char)[0]
        if category(char) == "Cf":
            continue
        if kind in "LMN" or char in "'" or (
            char == "." and index > 0 and index + 1 < len(value)
            and value[index - 1].isdigit() and value[index + 1].isdigit()
        ):
            pieces.append(char)
        elif char in ",;&":
            pieces.append(" | ")
        elif char == "₹":
            pieces.append(" inr ")
        elif char in "-+" and index + 1 < len(value) and value[index + 1].isdigit() and (
            not index or not value[index - 1].isdigit()
        ):
            pieces.append(char)
        else:
            pieces.append(" ")
    return " ".join("".join(pieces).split())


@lru_cache(maxsize=512)
def phrases(pack: str) -> frozenset[tuple[str, ...]]:
    return frozenset(tuple(normalize_voice(phrase).split()) for phrase in pack.split("|") if phrase)


def contains(tokens: tuple[str, ...], pack: str) -> bool:
    return any(tokens[index:index + len(phrase)] == phrase
               for phrase in phrases(pack) for index in range(len(tokens) - len(phrase) + 1))


def words_by_value(groups: dict) -> dict[tuple[str, ...], Decimal]:
    return {phrase: Decimal(value) for value, group in groups.items() for phrase in phrases(group)}


ATOMS = {
    **words_by_value(dict(enumerate(NUMBERS))), **words_by_value(TENS),
    **words_by_value(COMPOUNDS), **words_by_value(FRACTIONS),
}
SCALE = words_by_value({100: HUNDRED, 1000: THOUSAND})
CONNECTORS = {word[0] for word in phrases(JOIN)}


@dataclass(frozen=True)
class Number:
    start: int
    end: int
    value: Decimal


def numeric_token(token: str) -> Decimal | None:
    if re.fullmatch(r"[+-]?\d{1,12}(?:\.\d{1,6})?", token):
        try:
            return Decimal(token)
        except ArithmeticError:
            return None
    if not any(char in TAMIL_MULTIPLIERS for char in token):
        return None
    if not all(char.isdecimal() or char in TAMIL_MULTIPLIERS for char in token):
        return None
    total, digits = 0, ""
    for char in token:
        if char in TAMIL_MULTIPLIERS:
            total += int(digits or "1") * TAMIL_MULTIPLIERS[char]
            digits = ""
        else:
            digits += char
    return Decimal(total + int(digits or "0"))


def number_at(tokens: tuple[str, ...], start: int, *, articles: bool = False) -> Number | None:
    for size in range(min(4, len(tokens) - start), 0, -1):
        phrase = tokens[start:start + size]
        if size == 1 and not articles and phrase[0] in PROSE_ARTICLES:
            continue
        if phrase in ATOMS:
            return Number(start, start + size, ATOMS[phrase])
    value = numeric_token(tokens[start])
    if value is not None:
        return Number(start, start + 1, value)
    scale = SCALE.get(tokens[start:start + 1])
    return Number(start, start + 1, scale) if scale is not None else None


def extract_numbers(tokens: tuple[str, ...], *, articles: bool = False) -> list[Number]:
    results: list[Number] = []
    index = 0
    while index < len(tokens):
        number = number_at(tokens, index, articles=articles)
        if number is None:
            index += 1
            continue
        end = number.end
        group, total = number.value, Decimal(0)
        last_scale = Decimal(1000 if group >= 1000 else 100 if group >= 100 else 0)
        while end < len(tokens):
            next_index = end + int(tokens[end] in CONNECTORS)
            if next_index >= len(tokens):
                break
            scale = SCALE.get(tokens[next_index:next_index + 1])
            if scale and group > 0 and group < scale and next_index == end:
                group *= scale
                last_scale = scale
                end = next_index + 1
                if scale == 1000:
                    total += group
                    group = Decimal(0)
                continue
            tail = number_at(tokens, next_index, articles=articles)
            if tail is None or tail.value < 0:
                break
            if not (0 < tail.value < 1 or (last_scale and tail.value < last_scale)
                    or (20 <= group < 100 and group % 10 == 0 and 0 < tail.value < 10)):
                break
            group += tail.value
            if group >= 100:
                last_scale = max(last_scale, 100 if group < 1000 else 1000)
            end = tail.end
        results.append(Number(index, end, total + group))
        index = end
    return results


def fixed(value: Decimal, places: int) -> int | None:
    scaled = value * 10 ** places
    if scaled != scaled.to_integral_value() or not 0 < scaled <= 1_000_000_000:
        return None
    return int(scaled)
