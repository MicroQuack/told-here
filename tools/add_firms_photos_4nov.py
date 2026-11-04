"""Who was here and the photo strip, 4 Nov 2026 (brief: meta/BRIEF-FIRM-NAMES-AND-PHOTOS-4NOV.md).

Writes, on the object that feeds each factory card (the host place in places.json, or the model's pin):
  firms: [{name, years, source, source_note?}]  oldest first, firm facts only, each with a source we can link
  firms_today: {text, source}                   today's use, only where a source says it
  photos: [{src, thumb, caption, date?, credit, licence?, licence_link?, link?}]
          only pictures we may publish: Steve's own photos, or free-licence pictures with their credit.
          An archive picture cleared later goes in as one more entry, with the archive's exact credit line.
Run again safely: it replaces these three keys and nothing else.
"""
import json
from pathlib import Path

MAP = Path(__file__).resolve().parent.parent / "map" / "data"
SA2 = ("CC BY-SA 2.0", "https://creativecommons.org/licenses/by-sa/2.0/")
SA3 = ("CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0/")
BY4 = ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/")
HER = "https://her.northamptonshire.gov.uk/Monument/"
LBS = "https://britishlistedbuildings.co.uk/"


def steve(name, caption, date):
    return {"src": f"img/{name}", "thumb": f"img/thumbs/{name}", "caption": caption, "date": date,
            "credit": "Steve Hodges"}


def free(name, caption, date, credit, lic, link):
    p = {"src": f"img/{name}", "thumb": f"img/thumbs/{name}", "caption": caption, "credit": credit,
         "licence": lic[0], "licence_link": lic[1], "link": link}
    if date:
        p["date"] = date
    return p


def geo(n):
    return f"https://www.geograph.org.uk/photo/{n}"


# Keyed by model id. Sources were read on 4 Nov 2026.
CARDS = {
    "st-james-works": {
        "firms": [
            {"name": "A. E. Marlow", "years": "1900 to at least the late 1920s", "source": HER + "MNN171327"},
            {"name": "Hutton of Northampton and Hutton Welted Footwear", "years": "directories 1952-1960; 1966-1972",
             "source": "https://www.northamptonchron.co.uk/health/former-northampton-shoe-factory-worker-looks-for-answers-after-falling-ill-with-asbestos-cancer-5371919",
             "source_note": "Kelly's Directory of Northampton, 1952 and 1960 (West Northamptonshire Archives, DIR/KEL30 and DIR/KEL33)"},
        ],
        "photos": [
            steve("st-james-works-front-steve-2026.jpg", "St James' Works on Vicarage Road", "31 October 2026"),
            steve("st-james-works-vicarage-road-steve-2026.jpg", "The front block and its two gables", "31 October 2026"),
            steve("st-james-works-datestone-steve-2026.jpg", "The stone over the arch, dated AD 1900", "31 October 2026"),
        ],
    },
    "churchs": {
        "firms": [
            {"name": "Padmore & Barnes (the Moccasin Works)", "years": "from the late 1890s", "source": HER + "MNN172440"},
            {"name": "Church & Co.", "years": "from 1956-57", "source": HER + "MNN172440"},
        ],
        "firms_today": {"text": "Church's still makes shoes here.", "source": HER + "MNN172440"},
        "photos": [
            steve("churchs-offices-steve-2026.jpg", "The office block and tower", "31 October 2026"),
            steve("churchs-chimney-steve-2026.jpg", "The chimney and the Church's lantern", "31 October 2026"),
            steve("churchs-long-range-steve-2026.jpg", "The long factory range", "31 October 2026"),
        ],
    },
    "barratt": {
        "firms": [
            {"name": "W. Barratt & Co. (mail-order 'Footshape' boots)", "years": "built for them in 1913",
             "source": "https://historicengland.org.uk/listing/the-list/list-entry/1249269"},
            {"name": "Stylo", "years": "bought W. Barratt & Co. in 1964; moved out in 1968",
             "source": "https://nro-apw.adlibhosting.com/"},
        ],
        "photos": [
            {**steve("barratts-front-1nov-v3.jpg", "Barratt's Footshape Boot Works, straight on", "31 October 2026")},
            free("barratts-magerius.jpg", "Barratt's factory, Kingsthorpe Road", None, "Magerius", SA3,
                 "https://commons.wikimedia.org/wiki/File:Barratts_factory,_Northampton.jpg"),
        ],
    },
    "hawkins": {
        "firms": [
            {"name": "Hornby & West (the corner range)", "years": "about 1875", "source": HER + "MNN13319"},
            {"name": "G. T. Hawkins", "years": "late 1880s to 1996", "source": HER + "MNN13319"},
        ],
        "firms_today": {"text": "Flats: 89 apartments.",
                        "source": "https://northamptonchron.co.uk/business/take-a-look-inside-this-former-shoe-factory-in-northampton-which-has-reopened-as-89-stylish-apartments-4605486"},
        "photos": [
            free("hawkins-corner-allen-2026.jpg", "The former G. T. Hawkins factory", "18 September 2026", "Chris Allen", SA2, geo(8417643)),
            steve("hawkins-corner-steve-2026.jpg", "The corner of Overstone Road and St Michael's Road", "13 October 2026"),
        ],
    },
    "trickers": {
        "firms": [
            {"name": "R. E. Tricker", "years": "from 1904", "source": "https://trickers.com/pages/history"},
            {"name": "Pollard & Son, at No. 62", "years": "recorded 1916, 1928 and 1961", "source": HER + "MNN135061"},
        ],
        "firms_today": {"text": "Tricker's still makes shoes here.", "source": "https://en.wikipedia.org/wiki/Tricker%27s"},
        "photos": [
            steve("trickers-front-steve-2026.jpg", "Tricker's on St Michael's Road", "13 October 2026"),
            steve("trickers-lettering-steve-2026.jpg", "The R. E. Tricker Ltd lettering", "13 October 2026"),
            free("trickers-front-allen-2026.jpg", "Tricker's factory", "18 September 2026", "Chris Allen", SA2, geo(8417884)),
        ],
    },
    "crockett-jones": {
        "firms": [
            {"name": "Crockett & Jones", "years": "built for them in 1889-90",
             "source": LBS + "101391018-crockett-and-jones-northampton"},
        ],
        "firms_today": {"text": "Crockett & Jones still makes shoes here.", "source": "https://en.wikipedia.org/wiki/Crockett_%26_Jones"},
        "photos": [
            steve("crockett-jones-magee-steve-2026.jpg", "The Magee Street front", "13 October 2026"),
            steve("crockett-jones-magee-2-steve-2026.jpg", "Along Magee Street", "13 October 2026"),
        ],
    },
    "true-form": {
        "firms": [
            {"name": "J. Sears & Co. (True-Form Boot Co.)", "years": "1903-1967", "source": HER + "MNN172423"},
        ],
        "firms_today": {"text": "Flats. The Stimpson Avenue block was converted in about 1995.", "source": HER + "MNN172422"},
        "photos": [
            free("true-form-sears-house-allen-2026.jpg", "Sears House, part of the former True-Form factory", "18 September 2026",
                 "Chris Allen", SA2, geo(8418813)),
        ],
    },
    "manfield": {
        "firms": [
            {"name": "Manfield & Sons", "years": "1892-1992", "source": HER + "MNN106440"},
            {"name": "British Shoe Corporation (Manfield's owner)", "years": "from 1957", "source": HER + "MNN106440"},
        ],
        "photos": [
            free("manfield-bearas-2023.jpg", "The former Manfield front building, now the Burlington complex", "28 December 2023",
                 "Bearas", BY4, "https://commons.wikimedia.org/wiki/File:Burlington_Complex,_Northampton.jpg"),
        ],
    },
    "speedwell-works": {
        "firms": [
            {"name": "Singlehurst & Gulliver", "years": "the first firm here", "source": HER + "MNN135065"},
            {"name": "Edward Green", "years": "from 1929", "source": HER + "MNN135065"},
            {"name": "John Lobb", "years": "since 1993", "source": HER + "MNN135065"},
        ],
        "firms_today": {"text": "Westminster Works, where John Lobb makes its ready-to-wear shoes.", "source": geo(5546451)},
        "photos": [
            free("speedwell-sutton-2017.jpg", "John Lobb's Westminster Works, the former Speedwell Works", "21 September 2017",
                 "John Sutton", SA2, geo(5546451)),
        ],
    },
    "vulcan-works": {
        "firms": [
            {"name": "Henry Mobbs, engineers (boot and shoe machinery)", "years": "built for them about 1875; until the later 1890s",
             "source": HER + "MNN134961"},
            {"name": "Sphincter Grip Armoured Hose Company", "years": "bought the main factory in 1891", "source": HER + "MNN134961"},
            {"name": "Phipps & Co., shoe mercers", "years": "from the later 1890s; the whole site by 1937; still here in 1961",
             "source": HER + "MNN134961"},
        ],
        "firms_today": {"text": "A home for creative and digital businesses, opened in February 2023.",
                        "source": "https://www.westnorthants.gov.uk/news/vulcan-works-opens-northampton"},
        "photos": [
            free("vulcan-allen-2026.jpg", "Vulcan Works", "18 September 2026", "Chris Allen", SA2, geo(8418615)),
        ],
    },
    "miller-last-works": {
        "firms": [
            {"name": "O. A. Miller, last makers", "years": "1896-1902", "source": LBS + "101391020-miller-last-works-northampton"},
            {"name": "British United Shoe Machinery Co.", "years": "from 1902; lasts made here until the late 1960s",
             "source": LBS + "101391020-miller-last-works-northampton"},
            {"name": "Rushton Ablett Ltd and Park Lane Windows", "years": "here when it was listed in 2004",
             "source": LBS + "101391020-miller-last-works-northampton"},
        ],
    },
    "express-boot": {
        "firms": [
            {"name": "George Swan", "years": "recorded in 1907", "source": HER + "MNN136808"},
            {"name": "George Webb & Sons (Mentone Works)", "years": "1927 to the 1960s", "source": HER + "MNN136808"},
            {"name": "Ward-White footwear group", "years": "1960s to 1982", "source": HER + "MNN136808"},
        ],
        "firms_today": {"text": "Flats behind the kept front, converted in 1999.", "source": HER + "MNN136808"},
    },
    "globe-leather-works": {
        "firms": [
            {"name": "James Collier & Co., curriers and fancy-leather merchants", "years": "late 1880s to the 1950s",
             "source": LBS + "101390678-former-globe-leather-works-northampton"},
            {"name": "EMF, electrical suppliers", "years": "from the 1960s", "source": HER + "MNN134824"},
        ],
        "photos": [
            free("globe-allen-2026.jpg", "The former Globe Leather Works, Dunster Street", "18 September 2026",
                 "Chris Allen", SA2, geo(8417663)),
        ],
    },
}


def main():
    models = json.loads((MAP / "models.json").read_text())
    places = json.loads((MAP / "places.json").read_text())
    by_id = {p["id"]: p for p in places["places"]}
    for m in models["models"]:
        add = CARDS.get(m["id"])
        if not add:
            continue
        host = by_id.get(m.get("place"))
        card = host if host and not host.get("shown_by_model") and not host.get("off_map") else m.get("pin")
        if card is None:
            raise SystemExit(f"{m['id']}: no card to write to")
        for key in ("firms", "firms_today", "photos"):
            card.pop(key, None)
            if key in add:
                card[key] = add[key]
        for ph in add.get("photos", []):
            for k in ("src", "thumb"):
                if not (MAP.parent / ph[k]).exists():
                    raise SystemExit(f"missing {ph[k]}")
        print(m["id"], "->", "place " + host["id"] if card is host else "pin", len(add["firms"]), "firms,",
              len(add.get("photos", [])), "photos")
    (MAP / "models.json").write_text(json.dumps(models, indent=2, ensure_ascii=False) + "\n")
    (MAP / "places.json").write_text(json.dumps(places, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
