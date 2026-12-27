"""
AISE 3309 Group 8, Assignment 3, Task 3: data generation for flight_booking.

Writes a .sql file of INSERT statements that fits the Task 1 schema
(15 tables). Run the schema script first, then run the file this makes.

    python generate_data.py                  full data  -> task4.sql
    python generate_data.py --size small     test data  -> test_data.sql
    python generate_data.py --no-international   (if the group drops InternationalFlight)

The same seed always gives the same data, so everyone gets identical rows.
Only the Python standard library is used.
"""
import argparse
import hashlib
import math
import random
from datetime import date, datetime, time, timedelta

TODAY = date(2026, 11, 28)

# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------
# iata, icao, name, city, country, IANA timezone, winter UTC offset (h), lat, lon, region
AIRPORTS = [
    ("YYZ", "CYYZ", "Toronto Pearson International Airport", "Toronto", "Canada", "America/Toronto", -5, 43.68, -79.63, "CA"),
    ("YUL", "CYUL", "Montreal Trudeau International Airport", "Montreal", "Canada", "America/Toronto", -5, 45.47, -73.74, "CA"),
    ("YVR", "CYVR", "Vancouver International Airport", "Vancouver", "Canada", "America/Vancouver", -8, 49.19, -123.18, "CA"),
    ("YYC", "CYYC", "Calgary International Airport", "Calgary", "Canada", "America/Edmonton", -7, 51.13, -114.01, "CA"),
    ("YEG", "CYEG", "Edmonton International Airport", "Edmonton", "Canada", "America/Edmonton", -7, 53.31, -113.58, "CA"),
    ("YOW", "CYOW", "Ottawa Macdonald Cartier International Airport", "Ottawa", "Canada", "America/Toronto", -5, 45.32, -75.67, "CA"),
    ("YXU", "CYXU", "London International Airport", "London", "Canada", "America/Toronto", -5, 43.04, -81.15, "CA"),
    ("YHZ", "CYHZ", "Halifax Stanfield International Airport", "Halifax", "Canada", "America/Halifax", -4, 44.88, -63.51, "CA"),
    ("YWG", "CYWG", "Winnipeg James Armstrong Richardson International Airport", "Winnipeg", "Canada", "America/Winnipeg", -6, 49.91, -97.24, "CA"),
    ("YQB", "CYQB", "Quebec City Jean Lesage International Airport", "Quebec City", "Canada", "America/Toronto", -5, 46.79, -71.39, "CA"),
    ("YYJ", "CYYJ", "Victoria International Airport", "Victoria", "Canada", "America/Vancouver", -8, 48.65, -123.43, "CA"),
    ("YXE", "CYXE", "Saskatoon John G. Diefenbaker International Airport", "Saskatoon", "Canada", "America/Regina", -6, 52.17, -106.70, "CA"),
    ("YQR", "CYQR", "Regina International Airport", "Regina", "Canada", "America/Regina", -6, 50.43, -104.67, "CA"),
    ("YYT", "CYYT", "St. John's International Airport", "St. John's", "Canada", "America/St_Johns", -3.5, 47.62, -52.75, "CA"),
    ("JFK", "KJFK", "John F. Kennedy International Airport", "New York", "United States", "America/New_York", -5, 40.64, -73.78, "US"),
    ("LGA", "KLGA", "LaGuardia Airport", "New York", "United States", "America/New_York", -5, 40.78, -73.87, "US"),
    ("EWR", "KEWR", "Newark Liberty International Airport", "Newark", "United States", "America/New_York", -5, 40.69, -74.17, "US"),
    ("BOS", "KBOS", "Boston Logan International Airport", "Boston", "United States", "America/New_York", -5, 42.36, -71.01, "US"),
    ("ORD", "KORD", "O'Hare International Airport", "Chicago", "United States", "America/Chicago", -6, 41.98, -87.90, "US"),
    ("LAX", "KLAX", "Los Angeles International Airport", "Los Angeles", "United States", "America/Los_Angeles", -8, 33.94, -118.41, "US"),
    ("SFO", "KSFO", "San Francisco International Airport", "San Francisco", "United States", "America/Los_Angeles", -8, 37.62, -122.38, "US"),
    ("SEA", "KSEA", "Seattle Tacoma International Airport", "Seattle", "United States", "America/Los_Angeles", -8, 47.45, -122.31, "US"),
    ("MIA", "KMIA", "Miami International Airport", "Miami", "United States", "America/New_York", -5, 25.80, -80.29, "US"),
    ("ATL", "KATL", "Hartsfield Jackson Atlanta International Airport", "Atlanta", "United States", "America/New_York", -5, 33.64, -84.43, "US"),
    ("DFW", "KDFW", "Dallas Fort Worth International Airport", "Dallas", "United States", "America/Chicago", -6, 32.90, -97.04, "US"),
    ("DEN", "KDEN", "Denver International Airport", "Denver", "United States", "America/Denver", -7, 39.86, -104.67, "US"),
    ("LAS", "KLAS", "Harry Reid International Airport", "Las Vegas", "United States", "America/Los_Angeles", -8, 36.08, -115.15, "US"),
    ("MCO", "KMCO", "Orlando International Airport", "Orlando", "United States", "America/New_York", -5, 28.43, -81.31, "US"),
    ("PHX", "KPHX", "Phoenix Sky Harbor International Airport", "Phoenix", "United States", "America/Phoenix", -7, 33.43, -112.01, "US"),
    ("IAD", "KIAD", "Washington Dulles International Airport", "Washington", "United States", "America/New_York", -5, 38.95, -77.46, "US"),
    ("DTW", "KDTW", "Detroit Metropolitan Wayne County Airport", "Detroit", "United States", "America/Detroit", -5, 42.21, -83.35, "US"),
    ("LHR", "EGLL", "London Heathrow Airport", "London", "United Kingdom", "Europe/London", 0, 51.47, -0.45, "EU"),
    ("LGW", "EGKK", "London Gatwick Airport", "London", "United Kingdom", "Europe/London", 0, 51.15, -0.19, "EU"),
    ("CDG", "LFPG", "Paris Charles de Gaulle Airport", "Paris", "France", "Europe/Paris", 1, 49.01, 2.55, "EU"),
    ("AMS", "EHAM", "Amsterdam Airport Schiphol", "Amsterdam", "Netherlands", "Europe/Amsterdam", 1, 52.31, 4.76, "EU"),
    ("FRA", "EDDF", "Frankfurt Airport", "Frankfurt", "Germany", "Europe/Berlin", 1, 50.04, 8.56, "EU"),
    ("MUC", "EDDM", "Munich Airport", "Munich", "Germany", "Europe/Berlin", 1, 48.35, 11.79, "EU"),
    ("MAD", "LEMD", "Adolfo Suarez Madrid Barajas Airport", "Madrid", "Spain", "Europe/Madrid", 1, 40.47, -3.56, "EU"),
    ("BCN", "LEBL", "Barcelona El Prat Airport", "Barcelona", "Spain", "Europe/Madrid", 1, 41.30, 2.08, "EU"),
    ("FCO", "LIRF", "Rome Fiumicino Airport", "Rome", "Italy", "Europe/Rome", 1, 41.80, 12.25, "EU"),
    ("DUB", "EIDW", "Dublin Airport", "Dublin", "Ireland", "Europe/Dublin", 0, 53.42, -6.27, "EU"),
    ("LIS", "LPPT", "Lisbon Humberto Delgado Airport", "Lisbon", "Portugal", "Europe/Lisbon", 0, 38.77, -9.13, "EU"),
    ("ZRH", "LSZH", "Zurich Airport", "Zurich", "Switzerland", "Europe/Zurich", 1, 47.46, 8.55, "EU"),
    ("MEX", "MMMX", "Mexico City International Airport", "Mexico City", "Mexico", "America/Mexico_City", -6, 19.44, -99.07, "SUN"),
    ("CUN", "MMUN", "Cancun International Airport", "Cancun", "Mexico", "America/Cancun", -5, 21.04, -86.87, "SUN"),
    ("PUJ", "MDPC", "Punta Cana International Airport", "Punta Cana", "Dominican Republic", "America/Santo_Domingo", -4, 18.57, -68.36, "SUN"),
    ("MBJ", "MKJS", "Sangster International Airport", "Montego Bay", "Jamaica", "America/Jamaica", -5, 18.50, -77.91, "SUN"),
    ("NRT", "RJAA", "Narita International Airport", "Tokyo", "Japan", "Asia/Tokyo", 9, 35.77, 140.39, "ASIA"),
    ("HND", "RJTT", "Tokyo Haneda Airport", "Tokyo", "Japan", "Asia/Tokyo", 9, 35.55, 139.78, "ASIA"),
    ("ICN", "RKSI", "Incheon International Airport", "Seoul", "South Korea", "Asia/Seoul", 9, 37.46, 126.44, "ASIA"),
    ("SIN", "WSSS", "Singapore Changi Airport", "Singapore", "Singapore", "Asia/Singapore", 8, 1.36, 103.99, "ASIA"),
    ("DXB", "OMDB", "Dubai International Airport", "Dubai", "United Arab Emirates", "Asia/Dubai", 4, 25.25, 55.36, "ASIA"),
    ("SYD", "YSSY", "Sydney Kingsford Smith Airport", "Sydney", "Australia", "Australia/Sydney", 11, -33.94, 151.18, "ASIA"),
]
AP = {a[0]: a for a in AIRPORTS}
HUBS = ["YYZ", "YUL", "YVR", "YYC"]

TERMINALS = {"YYZ": ["1", "3"], "YVR": ["Domestic", "Intl"], "YUL": ["A", "B", "C"],
             "JFK": ["1", "4", "5", "7", "8"], "LHR": ["2", "3", "4", "5"], "CDG": ["1", "2E", "2F"],
             "ORD": ["1", "2", "3", "5"], "LAX": ["4", "5", "6", "7"], "NRT": ["1", "2"], "HND": ["1", "2", "3"],
             "DXB": ["1", "3"], "SYD": ["T1", "T2"], "FRA": ["1", "2"], "AMS": ["Main"], "LGW": ["North", "South"]}

AIRLINES = {"AC": "Air Canada", "WS": "WestJet", "PD": "Porter Airlines", "F8": "Flair Airlines",
            "TS": "Air Transat", "UA": "United Airlines", "AA": "American Airlines", "DL": "Delta Air Lines",
            "BA": "British Airways", "AF": "Air France", "KL": "KLM Royal Dutch Airlines", "LH": "Lufthansa",
            "IB": "Iberia", "AZ": "ITA Airways", "EI": "Aer Lingus", "TP": "TAP Air Portugal", "LX": "Swiss",
            "AM": "Aeromexico", "JL": "Japan Airlines", "KE": "Korean Air", "SQ": "Singapore Airlines",
            "EK": "Emirates", "QF": "Qantas"}
HOME_CARRIER = {"United Kingdom": "BA", "France": "AF", "Netherlands": "KL", "Germany": "LH", "Spain": "IB",
                "Italy": "AZ", "Ireland": "EI", "Portugal": "TP", "Switzerland": "LX", "Mexico": "AM",
                "Japan": "JL", "South Korea": "KE", "Singapore": "SQ", "United Arab Emirates": "EK",
                "Australia": "QF"}

MEALS = [  # IATA special meal codes. STML is the standard meal every flight offers (flaw 12 fix).
    ("STML", "Standard meal", "Standard"),
    ("VGML", "Vegan meal", "Vegetarian"),
    ("VLML", "Vegetarian lacto-ovo meal", "Vegetarian"),
    ("AVML", "Asian vegetarian meal", "Vegetarian"),
    ("KSML", "Kosher meal", "Religious"),
    ("MOML", "Muslim meal", "Religious"),
    ("HNML", "Hindu meal", "Religious"),
    ("GFML", "Gluten-free meal", "Medical"),
    ("DBML", "Diabetic meal", "Medical"),
    ("LSML", "Low salt meal", "Medical"),
    ("LFML", "Low fat meal", "Medical"),
    ("CHML", "Child meal", "Child"),
    ("BBML", "Baby meal", "Child"),
    ("FPML", "Fruit platter", "Other"),
    ("SFML", "Seafood meal", "Other"),
]

FIRST = ["Olivia", "Liam", "Emma", "Noah", "Charlotte", "William", "Amelia", "Benjamin", "Sophia", "Lucas",
         "Ava", "Ethan", "Chloe", "Jacob", "Maya", "Owen", "Isabella", "Logan", "Zoe", "Nathan", "Aisha",
         "Mohammed", "Priya", "Arjun", "Mei", "Wei", "Hana", "Kenji", "Sofia", "Mateo", "Camila", "Diego",
         "Fatima", "Omar", "Leila", "Yusuf", "Grace", "Daniel", "Hannah", "Samuel", "Nicole", "Raiden",
         "Isabelle", "Nora", "Michelle", "Ryan", "Emily", "Jason", "Sarah", "Kevin", "Jessica", "Matthew",
         "Lauren", "Andrew", "Megan", "Tyler", "Rachel", "Brandon", "Julia", "Eric", "Ananya", "Rohan",
         "Simran", "Harpreet", "Gurpreet", "Chen", "Min", "Ji-woo", "Seo-yeon", "Thomas", "Gabriel",
         "Elise", "Mathieu", "Camille", "Antoine", "Juliette", "Marc", "Chantal", "Kwame", "Amara"]
LAST = ["Smith", "Brown", "Tremblay", "Martin", "Roy", "Wilson", "MacDonald", "Gagnon", "Johnson", "Taylor",
        "Campbell", "Anderson", "Leblanc", "Lee", "White", "Thompson", "Cote", "Moore", "Bouchard", "Young",
        "Patel", "Singh", "Sharma", "Gill", "Chen", "Wang", "Li", "Zhang", "Nguyen", "Tran", "Kim", "Park",
        "Ricci", "Rossi", "Romano", "Silva", "Santos", "Garcia", "Rodriguez", "Lopez", "Hernandez", "Ali",
        "Khan", "Ahmed", "Hassan", "Ibrahim", "O'Brien", "Murphy", "Kelly", "Walsh", "Miller", "Davis",
        "Clark", "Lewis", "Walker", "Hall", "Allen", "King", "Wright", "Scott", "Green", "Baker", "Adams",
        "Nelson", "Hill", "Mitchell", "Roberts", "Carter", "Phillips", "Evans", "Turner", "Parker",
        "Morrison", "Fraser", "Stewart", "Ross", "Bergeron", "Pelletier", "Okafor", "Mensah"]
DOMAINS = ["gmail.com", "outlook.com", "hotmail.com", "yahoo.ca", "icloud.com", "uwo.ca", "rogers.com"]
STREETS = ["Richmond", "Oxford", "Dundas", "King", "Queen", "Wellington", "Main", "Maple", "Elm", "Cedar",
           "Pine", "Lakeshore", "Bloor", "Yonge", "Sherbrooke", "Granville", "Jasper", "Portage", "Spring Garden",
           "Victoria", "Albert", "Church", "Park", "Hillside", "Riverside", "Sunset", "Highland", "Woodward"]
STREET_TYPES = ["Street", "Avenue", "Road", "Drive", "Crescent", "Boulevard", "Court", "Lane"]
# city, province/state, postal first letter (Canada) or ZIP prefix (US), country, area code, home airport
CA_CITIES = [("Toronto", "Ontario", "M", "416", "YYZ"), ("Mississauga", "Ontario", "L", "905", "YYZ"),
             ("London", "Ontario", "N", "519", "YXU"), ("Ottawa", "Ontario", "K", "613", "YOW"),
             ("Hamilton", "Ontario", "L", "905", "YYZ"), ("Waterloo", "Ontario", "N", "519", "YYZ"),
             ("Montreal", "Quebec", "H", "514", "YUL"), ("Quebec City", "Quebec", "G", "418", "YQB"),
             ("Vancouver", "British Columbia", "V", "604", "YVR"), ("Victoria", "British Columbia", "V", "250", "YYJ"),
             ("Calgary", "Alberta", "T", "403", "YYC"), ("Edmonton", "Alberta", "T", "780", "YEG"),
             ("Winnipeg", "Manitoba", "R", "204", "YWG"), ("Saskatoon", "Saskatchewan", "S", "306", "YXE"),
             ("Regina", "Saskatchewan", "S", "306", "YQR"), ("Halifax", "Nova Scotia", "B", "902", "YHZ"),
             ("St. John's", "Newfoundland and Labrador", "A", "709", "YYT")]
CA_WEIGHTS = [16, 8, 12, 8, 5, 5, 10, 3, 9, 3, 7, 5, 3, 2, 1, 2, 1]
US_CITIES = [("New York", "New York", "100", "212"), ("Boston", "Massachusetts", "021", "617"),
             ("Chicago", "Illinois", "606", "312"), ("Seattle", "Washington", "981", "206"),
             ("Detroit", "Michigan", "482", "313"), ("Miami", "Florida", "331", "305")]
PURPOSES = ["Getaway", "Visit", "Holiday", "Conference", "Family Visit", "Reading Week", "Business Trip",
            "Winter Break", "Weekend", "Ski Trip", "Reunion", "Wedding"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (AP[a][7], AP[a][8], AP[b][7], AP[b][8]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def money(x):
    return round(x + 1e-9, 2)


def rand_date(rng, lo, hi):
    return lo + timedelta(days=rng.randint(0, (hi - lo).days))


# ---------------------------------------------------------------------------
# Generator
# ---------------------------------------------------------------------------
class Gen:
    def __init__(self, size, seed, international=True):
        self.rng = random.Random(seed)
        self.small = size == "small"
        self.international = international
        self.t = {}  # table name -> list of dict rows

    # --- airports -----------------------------------------------------------
    def airports(self):
        codes = [a[0] for a in AIRPORTS]
        if self.small:
            codes = ["YYZ", "YUL", "YVR", "YYC", "YXU", "YOW", "JFK", "ORD", "LHR", "CDG", "CUN", "NRT"]
        self.codes = codes
        self.t["Airport"] = [dict(iataCode=c, icaoCode=AP[c][1], airportName=AP[c][2], city=AP[c][3],
                                  country=AP[c][4], timezone=AP[c][5]) for c in codes]
        rows = []
        for c in codes:
            terms = TERMINALS.get(c) or [str(i) for i in range(1, self.rng.randint(1, 3) + 1)]
            rows += [dict(iataCode=c, terminal=t) for t in terms]
        self.terms = {c: [r["terminal"] for r in rows if r["iataCode"] == c] for c in codes}
        self.t["AirportTerminal"] = rows

    # --- consumers -------------------------------------------------------------
    def consumers(self):
        rng, n = self.rng, (25 if self.small else 2000)
        cons, phones, loyal, used, used_ms = [], [], [], set(), set()
        self.home = {}
        for i in range(n):
            f, l = rng.choice(FIRST), rng.choice(LAST)
            base = f"{f}.{l}".lower().replace("'", "").replace(" ", "")
            email = f"{base}{rng.randint(1, 999)}@{rng.choice(DOMAINS)}"
            while email in used:
                email = f"{base}{rng.randint(1000, 9999)}@{rng.choice(DOMAINS)}"
            used.add(email)
            dob = rand_date(rng, date(1950, 1, 1), date(2008, 11, 1))
            pw = hashlib.sha256(f"{email}:DemoPass2026".encode()).hexdigest()
            street = f"{rng.randint(1, 2999)} {rng.choice(STREETS)} {rng.choice(STREET_TYPES)}"
            if rng.random() < 0.88:
                city, prov, letter, area, home = rng.choices(CA_CITIES, CA_WEIGHTS)[0]
                d, L = "0123456789", "ABCEGHJKLMNPRSTVWXYZ"
                pc = f"{letter}{rng.choice(d)}{rng.choice(L)} {rng.choice(d)}{rng.choice(L)}{rng.choice(d)}"
                country = "Canada"
            else:
                city, prov, zp, area = rng.choice(US_CITIES)
                pc, country, home = f"{zp}{rng.randint(10, 99)}", "United States", None
            if home not in self.codes:
                home = "YYZ"
            self.home[email] = home
            row = dict(email=email, password=pw, fName=f, lName=l, dateOfBirth=dob, street=street, city=city,
                       stateProvince=prov, postalCode=pc, country=country)
            if rng.random() < 0.04:  # a few consumers never gave an address
                row.update(street=None, city=None, stateProvince=None, postalCode=None, country=None)
            cons.append(row)
            nums = set()
            for _ in range(1 if rng.random() < 0.7 else 2):
                nums.add(f"+1 {area} 555 {rng.randint(100, 9999):04d}" if not nums else
                         f"+1 {rng.choice(['416', '647', '519', '226', '438', '778'])} 555 {rng.randint(100, 9999):04d}")
            phones += [dict(email=email, phoneNo=p) for p in sorted(nums)]
            if rng.random() < 0.3:
                ms = f"FB{rng.randint(10**9, 10**10 - 1)}"
                while ms in used_ms:
                    ms = f"FB{rng.randint(10**9, 10**10 - 1)}"
                used_ms.add(ms)
                tier = rng.choices(["Bronze", "Silver", "Gold", "Platinum"], [50, 30, 15, 5])[0]
                pts = {"Bronze": (0, 24999), "Silver": (25000, 49999), "Gold": (50000, 99999),
                       "Platinum": (100000, 250000)}[tier]
                loyal.append(dict(email=email, membershipNo=ms, tier=tier, pointsBalance=rng.randint(*pts)))
        self.t["Consumer"], self.t["ConsumerPhone"], self.t["LoyaltyMember"] = cons, phones, loyal

    # --- routes ----------------------------------------------------------------
    def pick_airline(self, a, b):
        rng = self.rng
        ca, cb = AP[a][4], AP[b][4]
        foreign = cb if ca == "Canada" else ca
        if ca == cb == "Canada":
            return rng.choices(["AC", "WS", "PD", "F8"], [45, 30, 15, 10])[0]
        if foreign == "United States":
            return rng.choices(["AC", "WS", "PD", "UA", "AA", "DL"], [35, 20, 10, 12, 12, 11])[0]
        opts = ["AC", "TS"] + ([HOME_CARRIER[foreign]] if foreign in HOME_CARRIER else [])
        if AP[b][9] == "SUN" or AP[a][9] == "SUN":
            opts += ["WS", "F8"]
        return rng.choice(opts)

    def routes(self):
        rng = self.rng
        cands = set()
        hubs = [h for h in HUBS if h in self.codes]
        for h in hubs:
            for c in self.codes:
                if c != h and (AP[c][4] == "Canada" or c not in HUBS):
                    cands.add(tuple(sorted((h, c))))
        for a in self.codes:  # a few point to point Canada to sun and US routes
            for b in self.codes:
                if a < b and AP[a][4] == "Canada" and AP[b][9] in ("SUN", "US") and a not in HUBS:
                    cands.add((a, b))
        cands = sorted(cands)
        must = [p for p in cands if "YXU" in p]  # keep London, Ontario well served
        rest = [p for p in cands if p not in must]
        rng.shuffle(rest)
        n_pairs = 8 if self.small else 75
        pairs = (must + rest)[:n_pairs]
        used, routes = set(), []
        for a, b in pairs:
            al = self.pick_airline(a, b)
            dist = km(a, b)
            dur = round((dist / 820 + 0.45) * 12) / 12  # hours, 5 minute steps
            for dep, arr, parity in ((a, b, 1), (b, a, 0)):
                while True:
                    num = rng.randint(100, 1999) * 2 + parity
                    fn = f"{al}{num}"
                    if fn not in used:
                        used.add(fn)
                        break
                long_east = dist > 4500 and AP[arr][6] > AP[dep][6]
                tries = 0
                while True:
                    tries += 1
                    if long_east and tries < 60:
                        mins = rng.randint(17 * 12, 22 * 12 + 6) * 5
                    else:
                        mins = rng.randint(6 * 12, 21 * 12) * 5
                    dt = datetime(2026, 12, 1) + timedelta(minutes=mins)
                    utc = dt - timedelta(hours=AP[dep][6])
                    arr_local = utc + timedelta(hours=dur) + timedelta(hours=AP[arr][6])
                    shift = (arr_local.date() - dt.date()).days
                    if 0 <= shift <= (1 if tries < 200 else 2):
                        break
                routes.append(dict(flightNum=fn, airline=AIRLINES[al], departureCode=dep, arrivalCode=arr,
                                   departureTime=dt.time(), arrivalTime=arr_local.time().replace(second=0),
                                   _shift=shift, _km=dist, _dur=dur))
        self.route_list = routes
        self.t["Route"] = [{k: v for k, v in r.items() if not k.startswith("_")} for r in routes]
        self.rmap = {r["flightNum"]: r for r in routes}

    # --- flights ---------------------------------------------------------------------
    def flights(self):
        rng = self.rng
        start = date(2026, 11, 2)
        op_dates = [start + timedelta(days=5 * i) for i in range(24)]  # Nov 2 to Feb 26
        per_route = 2 if self.small else 3
        flights = []
        pairs = {}
        for r in self.route_list:
            key = tuple(sorted((r["departureCode"], r["arrivalCode"])))
            pairs.setdefault(key, []).append(r)
        for key, (r1, r2) in pairs.items():
            out_dates = sorted(rng.sample(op_dates[:-4], per_route))
            ret_dates = sorted({min(op_dates, key=lambda d: abs((d - (o + timedelta(days=rng.choice([5, 10, 15])))).days))
                                for o in out_dates})
            while len(ret_dates) < per_route:
                ret_dates = sorted(set(ret_dates) | {rng.choice(op_dates[4:])})
            for r, dates in ((r1, out_dates), (r2, ret_dates)):
                for d in dates:
                    if d < TODAY:
                        status = rng.choices(["Arrived", "Cancelled"], [97, 3])[0]
                    else:
                        status = rng.choices(["Scheduled", "Delayed", "Cancelled"], [92, 5, 3])[0]
                    dt_ = self.terms[r["departureCode"]]
                    at_ = self.terms[r["arrivalCode"]]
                    gate = lambda: f"{rng.choice('ABCDEF')}{rng.randint(1, 45)}"
                    has = rng.random() < 0.85
                    flights.append(dict(flightNum=r["flightNum"], departureDate=d,
                                        arrivalDate=d + timedelta(days=r["_shift"]), status=status,
                                        departureGate=gate() if has else None,
                                        departureTerminal=rng.choice(dt_) if has else None,
                                        arrivalGate=gate() if has else None,
                                        arrivalTerminal=rng.choice(at_) if has else None))
        self.t["Flight"] = flights
        self.fkey = {(f["flightNum"], f["departureDate"]): f for f in flights}

    def intl(self):
        rows = []
        for f in self.t["Flight"]:
            r = self.rmap[f["flightNum"]]
            cd, ca = AP[r["departureCode"]][4], AP[r["arrivalCode"]][4]
            if cd != ca:
                if ca == "Canada":
                    info = "Passport required. Declare goods to the Canada Border Services Agency on arrival."
                elif ca == "United States" and r["departureCode"] in ("YYZ", "YUL", "YVR", "YYC", "YOW", "YEG", "YWG", "YHZ"):
                    info = "Passport required. U.S. customs preclearance is completed at the departure airport."
                else:
                    info = f"Passport required. Complete the {ca} customs and immigration declaration before landing."
                rows.append(dict(flightNum=f["flightNum"], departureDate=f["departureDate"], customsInfo=info))
        self.t["InternationalFlight"] = rows if self.international else []

    # --- seats and fares ------------------------------------------------------------
    def seats_fares(self):
        rng = self.rng
        seats, fares = [], []
        self.cabins = {}
        for f in self.t["Flight"]:
            r = self.rmap[f["flightNum"]]
            long_haul = r["_km"] > 3000
            layout = [("Business", [1], "AC")]
            if long_haul:
                layout.append(("Premium Economy", [5], "ABC"))
            layout.append(("Economy", [20, 21, 22, 23] if not long_haul else [20, 21, 22], "ABC"))
            k = (f["flightNum"], f["departureDate"])
            self.cabins[k] = {}
            for cabin, rows, letters in layout:
                for row in rows:
                    for L in letters:
                        stype = {"A": "Window", "B": "Middle", "C": "Aisle"}[L]
                        seats.append(dict(flightNum=k[0], departureDate=k[1], seatNum=f"{row}{L}",
                                          cabinClass=cabin, seatType=stype))
                        self.cabins[k].setdefault(cabin, []).append(f"{row}{L}")
            econ = 55 + 0.11 * r["_km"] * rng.uniform(0.85, 1.2)
            mult = {"Economy": 1.0, "Premium Economy": 1.7, "Business": 3.4}
            for cabin, *_ in layout:
                base = money(econ * mult[cabin])
                taxes = money(30 + 0.13 * base)
                fares.append(dict(flightNum=k[0], departureDate=k[1], cabinClass=cabin, baseFare=base,
                                  taxesFees=taxes, currency="CAD"))
        self.t["Seat"], self.t["Fare"] = seats, fares
        self.fare = {(x["flightNum"], x["departureDate"], x["cabinClass"]): x["baseFare"] + x["taxesFees"]
                     for x in fares}

    # --- connections -----------------------------------------------------------------
    def connections(self):
        rng = self.rng
        by_origin = {}
        for f in self.t["Flight"]:
            by_origin.setdefault(self.rmap[f["flightNum"]]["departureCode"], []).append(f)
        cands = []
        for f in self.t["Flight"]:
            if f["status"] == "Cancelled":
                continue
            r = self.rmap[f["flightNum"]]
            arr = datetime.combine(f["arrivalDate"], r["arrivalTime"])
            for g in by_origin.get(r["arrivalCode"], []):
                rg = self.rmap[g["flightNum"]]
                if rg["arrivalCode"] == r["departureCode"] or g["status"] == "Cancelled":
                    continue
                dep = datetime.combine(g["departureDate"], rg["departureTime"])
                if timedelta(minutes=60) <= dep - arr <= timedelta(hours=20):
                    cands.append((f, g))
        rng.shuffle(cands)
        cands = cands[: (10 if self.small else 220)]
        self.t["FlightConnection"] = [dict(flightNum=f["flightNum"], departureDate=f["departureDate"],
                                           nextFlightNum=g["flightNum"], nextDepartureDate=g["departureDate"])
                                      for f, g in cands]
        self.conn_pairs = cands

    # --- meals -----------------------------------------------------------------------
    def meals(self):
        rng = self.rng
        self.t["Meal"] = [dict(mealCode=c, description=d, dietaryCategory=cat, price=0.00) for c, d, cat in MEALS]
        fm, self.offered = [], {}
        others = [m[0] for m in MEALS[1:]]
        for f in self.t["Flight"]:
            r = self.rmap[f["flightNum"]]
            k = (f["flightNum"], f["departureDate"])
            n = rng.randint(4, 8) if r["_km"] > 3000 else rng.randint(1, 3)
            codes = ["STML"] + sorted(rng.sample(others, n))
            self.offered[k] = codes
            fm += [dict(flightNum=k[0], departureDate=k[1], mealCode=c) for c in codes]
        self.t["FlightMeal"] = fm

    # --- trips and bookings -------------------------------------------------------------
    def trips_bookings(self):
        rng = self.rng
        trips, bookings = [], []
        taken = set()  # (flightNum, date, seat) held by an active booking
        refs = set()
        flights_from = {}
        for f in self.t["Flight"]:
            flights_from.setdefault(self.rmap[f["flightNum"]]["departureCode"], []).append(f)
        by_route = {}
        for f in self.t["Flight"]:
            by_route.setdefault(f["flightNum"], []).append(f)
        reverse = {}
        for r in self.route_list:
            for s in self.route_list:
                if s["departureCode"] == r["arrivalCode"] and s["arrivalCode"] == r["departureCode"]:
                    reverse[r["flightNum"]] = s["flightNum"]
        conn_from = {}
        for f, g in self.conn_pairs:
            conn_from.setdefault(self.rmap[f["flightNum"]]["departureCode"], []).append((f, g))

        def new_ref():
            alpha = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
            while True:
                x = "".join(rng.choice(alpha) for _ in range(6))
                if x not in refs:
                    refs.add(x)
                    return x

        def book(email, trip, f):
            k = (f["flightNum"], f["departureDate"])
            if f["status"] == "Cancelled":
                status = "Cancelled"
            else:
                status = rng.choices(["Confirmed", "Pending", "Cancelled"], [88, 5, 7])[0]
            cabin = rng.choices(["Economy", "Premium Economy", "Business"], [80, 12, 8])[0]
            if cabin not in self.cabins[k]:
                cabin = "Economy"
            seat = None
            if rng.random() < 0.9:
                free = [s for s in self.cabins[k][cabin] if (k[0], k[1], s) not in taken]
                if not free:
                    free = [s for c in self.cabins[k] for s in self.cabins[k][c] if (k[0], k[1], s) not in taken]
                    cabin = None
                if free:
                    seat = rng.choice(free)
                    if cabin is None:
                        cabin = next(c for c in self.cabins[k] if seat in self.cabins[k][c])
            if cabin is None:
                cabin = "Economy"
            if seat and status != "Cancelled":
                taken.add((k[0], k[1], seat))
            latest = min(f["departureDate"] - timedelta(days=1), TODAY - timedelta(days=1))
            earliest = max(f["departureDate"] - timedelta(days=120), date(2026, 6, 1))
            bdate = rand_date(rng, earliest, latest) if earliest <= latest else latest
            meal = "STML" if rng.random() < 0.8 else rng.choice(self.offered[k])
            price = money(self.fare[(k[0], k[1], cabin)] * rng.uniform(0.85, 1.15))
            bookings.append(dict(bookingRefNum=new_ref(), bookingDate=bdate, status=status, pricePaid=price,
                                 email=email, tripName=trip, flightNum=k[0], departureDate=k[1], seatNum=seat,
                                 mealCode=meal))

        for c in self.t["Consumer"]:
            email = c["email"]
            n_trips = rng.choices([0, 1, 2, 3], [18, 45, 27, 10])[0]
            names = set()
            for _ in range(n_trips):
                kind = rng.choices(["oneway", "round", "connect", "empty"], [25, 48, 12, 15])[0]
                home = self.home[email]
                pool = flights_from.get(home) or self.t["Flight"]
                legs = []
                if kind == "connect" and conn_from.get(home):
                    legs = list(rng.choice(conn_from[home]))
                elif kind in ("oneway", "round", "connect"):
                    f = rng.choice(pool)
                    legs = [f]
                    if kind == "round" and f["flightNum"] in reverse:
                        back = [g for g in by_route[reverse[f["flightNum"]]] if g["departureDate"] > f["arrivalDate"]]
                        if back:
                            legs.append(min(back, key=lambda g: g["departureDate"]))
                if legs:
                    final = legs[-2] if (kind == "round" and len(legs) == 2) else legs[-1]
                    dest = AP[self.rmap[final["flightNum"]]["arrivalCode"]][3]
                    start = legs[0]["departureDate"]
                    end = legs[-1]["arrivalDate"] + (timedelta(days=rng.randint(2, 10)) if len(legs) == 1 or kind == "connect" else timedelta(0))
                else:
                    dest = AP[rng.choice(self.codes)][3]
                    start = rand_date(rng, date(2026, 12, 15), date(2027, 4, 30))
                    end = start + timedelta(days=rng.randint(2, 14))
                name = f"{dest} {rng.choice(PURPOSES)}"
                while name in names:
                    name = f"{dest} {rng.choice(PURPOSES)} {start.year}"
                    if name in names:
                        name = f"{dest} Trip {len(names) + 1}"
                names.add(name)
                optional_dates = rng.random() < 0.05 and not legs
                trips.append(dict(email=email, tripName=name, destination=dest,
                                  startDate=None if optional_dates else start,
                                  endDate=None if optional_dates else end))
                for f in legs:
                    book(email, name, f)
        self.t["Trip"], self.t["Booking"] = trips, bookings

    def build(self):
        self.airports()
        self.consumers()
        self.routes()
        self.flights()
        self.intl()
        self.seats_fares()
        self.connections()
        self.meals()
        self.trips_bookings()
        return self.t


# ---------------------------------------------------------------------------
# SQL output
# ---------------------------------------------------------------------------
ORDER = ["Airport", "AirportTerminal", "Consumer", "ConsumerPhone", "LoyaltyMember", "Trip", "Route", "Flight",
         "InternationalFlight", "Fare", "FlightConnection", "Seat", "Meal", "FlightMeal", "Booking"]


def sql_value(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, float):
        return f"{v:.2f}"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, (date, time)):
        return f"'{v.isoformat()}'"
    return "'" + str(v).replace("'", "''") + "'"


def write_sql(tables, path, label):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("-- =====================================================================\n")
        fh.write("-- AISE 3309 Group 8, Assignment 3, Task 3: data for flight_booking\n")
        fh.write(f"-- {label}. Generated by generate_data.py. Run the Task 1 schema first.\n")
        fh.write("-- Passwords are SHA-256 hashes of demo values, never real passwords.\n")
        fh.write("-- =====================================================================\n\n")
        fh.write("USE flight_booking;\n\n")
        for t in ORDER:
            rows = tables.get(t, [])
            fh.write(f"-- {t}: {len(rows)} rows\n")
            if not rows:
                fh.write("\n")
                continue
            cols = list(rows[0].keys())
            for i in range(0, len(rows), 250):
                chunk = rows[i:i + 250]
                fh.write(f"INSERT INTO {t} ({', '.join(cols)}) VALUES\n")
                fh.write(",\n".join("  (" + ", ".join(sql_value(r[c]) for c in cols) + ")" for r in chunk))
                fh.write(";\n")
            fh.write("\n")


def main():
    ap = argparse.ArgumentParser(description="Generate flight_booking data")
    ap.add_argument("--size", choices=["small", "full"], default="full")
    ap.add_argument("--seed", type=int, default=3309)
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-international", action="store_true",
                    help="leave InternationalFlight empty if the group drops that table")
    a = ap.parse_args()
    out = a.out or ("test_data.sql" if a.size == "small" else "task4.sql")
    tables = Gen(a.size, a.seed, not a.no_international).build()
    write_sql(tables, out, "Small test dataset" if a.size == "small" else "Full dataset")
    print(f"Wrote {out}")
    for t in ORDER:
        print(f"  {t:<20}{len(tables.get(t, [])):>6} rows")


if __name__ == "__main__":
    main()
