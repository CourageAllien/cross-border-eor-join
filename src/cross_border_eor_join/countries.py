from __future__ import annotations

import re
import unicodedata

# ISO 3166-1 alpha-2 to English short name. Covers the jurisdictions this playbook
# is most likely to see on public ATS boards, plus remaining UN members.
ISO_COUNTRY_NAMES: dict[str, str] = {
    "AD": "Andorra",
    "AE": "United Arab Emirates",
    "AF": "Afghanistan",
    "AG": "Antigua and Barbuda",
    "AL": "Albania",
    "AM": "Armenia",
    "AO": "Angola",
    "AR": "Argentina",
    "AT": "Austria",
    "AU": "Australia",
    "AZ": "Azerbaijan",
    "BA": "Bosnia and Herzegovina",
    "BB": "Barbados",
    "BD": "Bangladesh",
    "BE": "Belgium",
    "BF": "Burkina Faso",
    "BG": "Bulgaria",
    "BH": "Bahrain",
    "BI": "Burundi",
    "BJ": "Benin",
    "BN": "Brunei",
    "BO": "Bolivia",
    "BR": "Brazil",
    "BS": "Bahamas",
    "BT": "Bhutan",
    "BW": "Botswana",
    "BY": "Belarus",
    "BZ": "Belize",
    "CA": "Canada",
    "CD": "Democratic Republic of the Congo",
    "CF": "Central African Republic",
    "CG": "Republic of the Congo",
    "CH": "Switzerland",
    "CI": "Cote d'Ivoire",
    "CL": "Chile",
    "CM": "Cameroon",
    "CN": "China",
    "CO": "Colombia",
    "CR": "Costa Rica",
    "CU": "Cuba",
    "CV": "Cabo Verde",
    "CY": "Cyprus",
    "CZ": "Czechia",
    "DE": "Germany",
    "DJ": "Djibouti",
    "DK": "Denmark",
    "DM": "Dominica",
    "DO": "Dominican Republic",
    "DZ": "Algeria",
    "EC": "Ecuador",
    "EE": "Estonia",
    "EG": "Egypt",
    "ER": "Eritrea",
    "ES": "Spain",
    "ET": "Ethiopia",
    "FI": "Finland",
    "FJ": "Fiji",
    "FM": "Micronesia",
    "FR": "France",
    "GA": "Gabon",
    "GB": "United Kingdom",
    "GD": "Grenada",
    "GE": "Georgia",
    "GH": "Ghana",
    "GM": "Gambia",
    "GN": "Guinea",
    "GQ": "Equatorial Guinea",
    "GR": "Greece",
    "GT": "Guatemala",
    "GW": "Guinea-Bissau",
    "GY": "Guyana",
    "HK": "Hong Kong",
    "HN": "Honduras",
    "HR": "Croatia",
    "HT": "Haiti",
    "HU": "Hungary",
    "ID": "Indonesia",
    "IE": "Ireland",
    "IL": "Israel",
    "IN": "India",
    "IQ": "Iraq",
    "IR": "Iran",
    "IS": "Iceland",
    "IT": "Italy",
    "JM": "Jamaica",
    "JO": "Jordan",
    "JP": "Japan",
    "KE": "Kenya",
    "KG": "Kyrgyzstan",
    "KH": "Cambodia",
    "KI": "Kiribati",
    "KM": "Comoros",
    "KN": "Saint Kitts and Nevis",
    "KP": "North Korea",
    "KR": "South Korea",
    "KW": "Kuwait",
    "KZ": "Kazakhstan",
    "LA": "Laos",
    "LB": "Lebanon",
    "LC": "Saint Lucia",
    "LI": "Liechtenstein",
    "LK": "Sri Lanka",
    "LR": "Liberia",
    "LS": "Lesotho",
    "LT": "Lithuania",
    "LU": "Luxembourg",
    "LV": "Latvia",
    "LY": "Libya",
    "MA": "Morocco",
    "MC": "Monaco",
    "MD": "Moldova",
    "ME": "Montenegro",
    "MG": "Madagascar",
    "MH": "Marshall Islands",
    "MK": "North Macedonia",
    "ML": "Mali",
    "MM": "Myanmar",
    "MN": "Mongolia",
    "MO": "Macao",
    "MR": "Mauritania",
    "MT": "Malta",
    "MU": "Mauritius",
    "MV": "Maldives",
    "MW": "Malawi",
    "MX": "Mexico",
    "MY": "Malaysia",
    "MZ": "Mozambique",
    "NA": "Namibia",
    "NE": "Niger",
    "NG": "Nigeria",
    "NI": "Nicaragua",
    "NL": "Netherlands",
    "NO": "Norway",
    "NP": "Nepal",
    "NR": "Nauru",
    "NZ": "New Zealand",
    "OM": "Oman",
    "PA": "Panama",
    "PE": "Peru",
    "PG": "Papua New Guinea",
    "PH": "Philippines",
    "PK": "Pakistan",
    "PL": "Poland",
    "PT": "Portugal",
    "PW": "Palau",
    "PY": "Paraguay",
    "QA": "Qatar",
    "RO": "Romania",
    "RS": "Serbia",
    "RU": "Russia",
    "RW": "Rwanda",
    "SA": "Saudi Arabia",
    "SB": "Solomon Islands",
    "SC": "Seychelles",
    "SD": "Sudan",
    "SE": "Sweden",
    "SG": "Singapore",
    "SI": "Slovenia",
    "SK": "Slovakia",
    "SL": "Sierra Leone",
    "SM": "San Marino",
    "SN": "Senegal",
    "SO": "Somalia",
    "SR": "Suriname",
    "SS": "South Sudan",
    "ST": "Sao Tome and Principe",
    "SV": "El Salvador",
    "SY": "Syria",
    "SZ": "Eswatini",
    "TD": "Chad",
    "TG": "Togo",
    "TH": "Thailand",
    "TJ": "Tajikistan",
    "TL": "Timor-Leste",
    "TM": "Turkmenistan",
    "TN": "Tunisia",
    "TO": "Tonga",
    "TR": "Turkey",
    "TT": "Trinidad and Tobago",
    "TV": "Tuvalu",
    "TW": "Taiwan",
    "TZ": "Tanzania",
    "UA": "Ukraine",
    "UG": "Uganda",
    "US": "United States",
    "UY": "Uruguay",
    "UZ": "Uzbekistan",
    "VA": "Vatican City",
    "VC": "Saint Vincent and the Grenadines",
    "VE": "Venezuela",
    "VN": "Vietnam",
    "VU": "Vanuatu",
    "WS": "Samoa",
    "XK": "Kosovo",
    "YE": "Yemen",
    "ZA": "South Africa",
    "ZM": "Zambia",
    "ZW": "Zimbabwe",
}

COUNTRY_ALIASES: dict[str, str] = {
    "usa": "US",
    "u.s.": "US",
    "u.s.a.": "US",
    "u.s.a": "US",
    "us": "US",
    "united states of america": "US",
    "united states": "US",
    "america": "US",
    "uk": "GB",
    "u.k.": "GB",
    "u.k": "GB",
    "great britain": "GB",
    "britain": "GB",
    "england": "GB",
    "scotland": "GB",
    "wales": "GB",
    "northern ireland": "GB",
    "united kingdom": "GB",
    "holland": "NL",
    "the netherlands": "NL",
    "netherlands": "NL",
    "czechia": "CZ",
    "czech republic": "CZ",
    "south korea": "KR",
    "korea": "KR",
    "republic of korea": "KR",
    "north korea": "KP",
    "russia": "RU",
    "russian federation": "RU",
    "viet nam": "VN",
    "vietnam": "VN",
    "uae": "AE",
    "ivory coast": "CI",
    "cote divoire": "CI",
    "cote d ivoire": "CI",
    "taiwan": "TW",
    "hong kong": "HK",
    "hong kong sar": "HK",
    "macau": "MO",
    "macao": "MO",
    "deutschland": "DE",
    "espana": "ES",
    "italia": "IT",
    "brasil": "BR",
    "mexico": "MX",
    "turkiye": "TR",
    "turkey": "TR",
}

US_STATES: dict[str, str] = {
    "alabama": "AL",
    "alaska": "AK",
    "arizona": "AZ",
    "arkansas": "AR",
    "california": "CA",
    "colorado": "CO",
    "connecticut": "CT",
    "delaware": "DE",
    "florida": "FL",
    "georgia": "GA",
    "hawaii": "HI",
    "idaho": "ID",
    "illinois": "IL",
    "indiana": "IN",
    "iowa": "IA",
    "kansas": "KS",
    "kentucky": "KY",
    "louisiana": "LA",
    "maine": "ME",
    "maryland": "MD",
    "massachusetts": "MA",
    "michigan": "MI",
    "minnesota": "MN",
    "mississippi": "MS",
    "missouri": "MO",
    "montana": "MT",
    "nebraska": "NE",
    "nevada": "NV",
    "new hampshire": "NH",
    "new jersey": "NJ",
    "new mexico": "NM",
    "new york": "NY",
    "north carolina": "NC",
    "north dakota": "ND",
    "ohio": "OH",
    "oklahoma": "OK",
    "oregon": "OR",
    "pennsylvania": "PA",
    "rhode island": "RI",
    "south carolina": "SC",
    "south dakota": "SD",
    "tennessee": "TN",
    "texas": "TX",
    "utah": "UT",
    "vermont": "VT",
    "virginia": "VA",
    "washington": "WA",
    "west virginia": "WV",
    "wisconsin": "WI",
    "wyoming": "WY",
    "district of columbia": "DC",
    "washington dc": "DC",
    "washington d.c.": "DC",
}

US_STATE_CODES = set(US_STATES.values()) | {"DC"}

# US state codes that are also ISO country codes. City context decides.
AMBIGUOUS_US_STATE_ISO = US_STATE_CODES & set(ISO_COUNTRY_NAMES)

CA_PROVINCES: dict[str, str] = {
    "alberta": "AB",
    "british columbia": "BC",
    "manitoba": "MB",
    "new brunswick": "NB",
    "newfoundland": "NL",
    "newfoundland and labrador": "NL",
    "nova scotia": "NS",
    "ontario": "ON",
    "prince edward island": "PE",
    "quebec": "QC",
    "saskatchewan": "SK",
    "northwest territories": "NT",
    "nunavut": "NU",
    "yukon": "YT",
}
CA_PROVINCE_CODES = set(CA_PROVINCES.values())

CITY_TO_COUNTRY: dict[str, str] = {
    "san francisco": "US",
    "new york": "US",
    "new york city": "US",
    "nyc": "US",
    "brooklyn": "US",
    "los angeles": "US",
    "seattle": "US",
    "austin": "US",
    "chicago": "US",
    "boston": "US",
    "denver": "US",
    "miami": "US",
    "atlanta": "US",
    "dallas": "US",
    "houston": "US",
    "washington": "US",
    "palo alto": "US",
    "mountain view": "US",
    "san jose": "US",
    "san diego": "US",
    "philadelphia": "US",
    "phoenix": "US",
    "portland": "US",
    "minneapolis": "US",
    "detroit": "US",
    "nashville": "US",
    "raleigh": "US",
    "salt lake city": "US",
    "toronto": "CA",
    "vancouver": "CA",
    "montreal": "CA",
    "ottawa": "CA",
    "calgary": "CA",
    "london": "GB",
    "manchester": "GB",
    "edinburgh": "GB",
    "birmingham": "GB",
    "bristol": "GB",
    "cambridge": "GB",
    "oxford": "GB",
    "dublin": "IE",
    "berlin": "DE",
    "munich": "DE",
    "munchen": "DE",
    "hamburg": "DE",
    "frankfurt": "DE",
    "cologne": "DE",
    "koln": "DE",
    "amsterdam": "NL",
    "rotterdam": "NL",
    "utrecht": "NL",
    "paris": "FR",
    "lyon": "FR",
    "madrid": "ES",
    "barcelona": "ES",
    "lisbon": "PT",
    "lisboa": "PT",
    "rome": "IT",
    "milan": "IT",
    "milano": "IT",
    "zurich": "CH",
    "geneva": "CH",
    "stockholm": "SE",
    "oslo": "NO",
    "copenhagen": "DK",
    "helsinki": "FI",
    "warsaw": "PL",
    "krakow": "PL",
    "prague": "CZ",
    "vienna": "AT",
    "brussels": "BE",
    "budapest": "HU",
    "bucharest": "RO",
    "athens": "GR",
    "lisbon": "PT",
    "tel aviv": "IL",
    "dubai": "AE",
    "abu dhabi": "AE",
    "singapore": "SG",
    "tokyo": "JP",
    "osaka": "JP",
    "seoul": "KR",
    "sydney": "AU",
    "melbourne": "AU",
    "auckland": "NZ",
    "sao paulo": "BR",
    "rio de janeiro": "BR",
    "mexico city": "MX",
    "guadalajara": "MX",
    "monterrey": "MX",
    "buenos aires": "AR",
    "santiago": "CL",
    "bogota": "CO",
    "lima": "PE",
    "bangalore": "IN",
    "bengaluru": "IN",
    "mumbai": "IN",
    "delhi": "IN",
    "new delhi": "IN",
    "hyderabad": "IN",
    "pune": "IN",
    "chennai": "IN",
    "jakarta": "ID",
    "manila": "PH",
    "bangkok": "TH",
    "kuala lumpur": "MY",
    "ho chi minh city": "VN",
    "hanoi": "VN",
    "lagos": "NG",
    "nairobi": "KE",
    "johannesburg": "ZA",
    "cape town": "ZA",
    "cairo": "EG",
    "istanbul": "TR",
}

GENERIC_REMOTE_PATTERNS = (
    r"\bremote\b",
    r"\bworldwide\b",
    r"\bworld[\s-]?wide\b",
    r"\banywhere\b",
    r"\bglobal\b",
    r"\bwork from anywhere\b",
    r"\bdistributed\b",
    r"\bemea\b",
    r"\bapac\b",
    r"\blatam\b",
    r"\bamer\b",
    r"\bnorth america\b",
    r"\beurope\b",
    r"\basia\b",
    r"\beu\b",
    r"\bunited states remote\b",
)

_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")


COUNTRY_DISPLAY_NAMES: dict[str, str] = {
    "AE": "the United Arab Emirates",
    "GB": "the United Kingdom",
    "NL": "the Netherlands",
    "US": "the United States",
    "CZ": "Czechia",
    "PH": "the Philippines",
}


def country_name(code: str) -> str:
    return ISO_COUNTRY_NAMES.get(code.upper(), code.upper())


def country_display_name(code: str) -> str:
    upper = code.upper()
    return COUNTRY_DISPLAY_NAMES.get(upper, country_name(upper))


def normalize_hq_country(value: str) -> str:
    parsed = parse_country(value)
    if parsed:
        return parsed
    cleaned = _clean(value).upper()
    if cleaned in ISO_COUNTRY_NAMES:
        return cleaned
    raise ValueError(f"Could not normalize hq_country: {value!r}")


def parse_country(location: str, country_hint: str = "") -> str | None:
    """Return an ISO 3166-1 alpha-2 code, or None if no specific country is named."""
    if country_hint:
        hinted = _parse_country_core(country_hint)
        if hinted:
            return hinted
    if not location or not str(location).strip():
        return None
    return _parse_country_core(location)


def is_generic_remote(location: str) -> bool:
    text = _clean(location)
    if not text:
        return False
    if parse_country(location):
        return False
    return any(re.search(pattern, text) for pattern in GENERIC_REMOTE_PATTERNS)


def is_cross_border(job_country: str | None, hq_country: str) -> bool:
    if not job_country:
        return False
    return job_country.upper() != hq_country.upper()


def _parse_country_core(location: str) -> str | None:
    text = _clean(location)
    if not text:
        return None

    named = _match_named_country(text)
    city_hit = _match_city(text)
    us_state_hit = _match_us_state(text)
    ca_prov_hit = _match_ca_province(text)

    # "Atlanta, Georgia" is the US state; "Tbilisi, Georgia" is the country.
    if named == "GE" and city_hit == "US":
        return "US"
    if named:
        return named

    tokens = [tok for tok in re.split(r"[\s,/|]+", text) if tok]
    last = tokens[-1] if tokens else ""
    last_upper = last.upper()

    if last_upper in ISO_COUNTRY_NAMES:
        if last_upper in AMBIGUOUS_US_STATE_ISO:
            if city_hit:
                return city_hit
            # "Indianapolis, IN" / "Wilmington, DE" are US state abbreviations.
            if len(tokens) >= 2:
                return "US"
            if us_state_hit:
                return "US"
        return last_upper

    if last_upper in US_STATE_CODES:
        return "US"
    if last_upper in CA_PROVINCE_CODES and last_upper not in ISO_COUNTRY_NAMES:
        return "CA"

    if us_state_hit and not named:
        return "US"
    if ca_prov_hit:
        return "CA"
    if city_hit:
        return city_hit
    return None


def _match_named_country(text: str) -> str | None:
    # Longest alias / country name first so "united states" wins over "states".
    candidates: list[tuple[str, str]] = []
    for alias, code in COUNTRY_ALIASES.items():
        candidates.append((alias, code))
    for code, name in ISO_COUNTRY_NAMES.items():
        candidates.append((_clean(name), code))
    candidates.sort(key=lambda item: len(item[0]), reverse=True)
    for alias, code in candidates:
        if not alias:
            continue
        if re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", text):
            return code
    return None


def _match_city(text: str) -> str | None:
    cities = sorted(CITY_TO_COUNTRY, key=len, reverse=True)
    for city in cities:
        if re.search(rf"(?<!\w){re.escape(city)}(?!\w)", text):
            return CITY_TO_COUNTRY[city]
    return None


def _match_us_state(text: str) -> str | None:
    names = sorted(US_STATES, key=len, reverse=True)
    for name in names:
        if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text):
            return "US"
    return None


def _match_ca_province(text: str) -> str | None:
    names = sorted(CA_PROVINCES, key=len, reverse=True)
    for name in names:
        if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text):
            return "CA"
    tokens = [tok.upper() for tok in re.split(r"[\s,/|]+", text) if tok]
    if tokens and tokens[-1] in CA_PROVINCE_CODES and tokens[-1] not in ISO_COUNTRY_NAMES:
        return "CA"
    return None


def _clean(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("&", " and ")
    text = _PUNCT_RE.sub(" ", text.lower())
    return _SPACE_RE.sub(" ", text).strip()
