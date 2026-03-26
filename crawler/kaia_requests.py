import json
import time
from collections import defaultdict
from urllib.parse import quote

import requests
from datetime import datetime, timezone, timedelta

PROXY_PASSWORD="Almosafer_123"
PROXY_USERNAME="developer_z0AWY"

def get_rotating_proxy():
    proxy_username = PROXY_USERNAME
    proxy_password = PROXY_PASSWORD

    proxy_host = "pr.oxylabs.io"
    proxy_port = "7777"
    proxy_url = f"http://{proxy_username}:{proxy_password}@{proxy_host}:{proxy_port}"
    return {"http": proxy_url, "https": proxy_url}

def get_req(url, max_retries=5, base_delay=5):
    retries = 0
    session = requests.session()
    session.proxies = get_rotating_proxy()

    while retries < max_retries:
        try:
            headers = {
                "Accept": "application/json",
                "Accept-Language": "en-US,en;q=0.9",
                "Authorization": "Basic dGVzdGVyOlRoZVMzY3JldA==",
                "Cache-Control": "no-cache",
                "Odata-Version": "4.0",
                "Pragma": "no-cache",
                "Prefer": "odata.maxpagesize=20",
                "Priority": "u=1, i",
                "sec-ch-ua": '"Chromium";v="146", "Not-A.Brand";v="24", "Google Chrome";v="146"',
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": '"Windows"',
                "sec-fetch-dest": "empty",
                "sec-fetch-mode": "cors",
                "sec-fetch-site": "same-origin",
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36"
            }

            response = session.get(url, headers= headers)
            response.raise_for_status()

            return response
        except Exception as error:
            print(f"attempt {retries + 1} failed:\n\t"
                  f"{error}\n\t")
            retries += 1
            if retries < max_retries:
                delay = base_delay * (2 ** (retries - 1))  # Exponential backoff
                print(f"Retrying in {delay} seconds...")
                time.sleep(delay)
                print(f"Rotating proxy")
                proxy = get_rotating_proxy()
                session.proxies = proxy
    print(f"Max retries exceeded")
    return None

def get_url(payload):
    # Format it
    timestamp = payload["date"].strftime("%Y-%m-%dT%H:%M:%S.000%z")

    # Insert colon in timezone offset
    full_date = timestamp[:-2] + ":" + timestamp[-2:]

    date_only = timestamp.split("T")[0]

    # Encode the datetime properly
    encoded_full_date = quote(full_date, safe="")

    filter_data = f"(EarlyOrDelayedDateTime%20ge%20{encoded_full_date}%20and" \
                   f"%20EarlyOrDelayedDateTime%20lt%20{date_only}T23:59:59.999%2B03:00)%20and" \
                   f"%20PublicRemark/Code%20ne%20%27NOP%27%20and%20tolower(FlightNature)%20eq%20" \
                   f"%27{payload['flight_nature']}%27"
    if payload["terminal"]:
        filter_data = filter_data+f"  and Terminal eq '{payload['terminal']}'"

    url = (f"https://www.kaia.sa/ext-api/flightsearch/flights?filter={filter_data}&$orderby=EarlyOrDelayedDateTime&$top=20&$skip=0&$count=true")

    return url


def get_results(response):
    flights = json.loads(response.content)
    results = []

    for flight in flights["value"]:
        data = defaultdict()

        data["Scheduled(GMT + 3)"] = flight["STODateTime"]
        data["Departing to"] = flight["RouteDestinationAirport"].get("Name")
        data["Arriving from"] = flight["RouteOriginAirport"].get("Name")
        data["Terminal"] = flight["Terminal"]
        data["Flight Information"] = f"{flight['FullFlightNumber'] + flight['Airline'].get('Name')}"
        data["DetailsStatus"] = flight["PublicRemark"].get("DescriptionEn")
        data["FlightNature"] = flight["FlightNature"]

        results.append(data)

# [Scheduled(GMT + 3): "STODateTime"
#    | Departing to ( when we search for departure ) :"RouteDestinationAirport" ->"Name"/"City"/"Country"
#    | Terminal: "Terminal"
#    | Flight Information: ["FullFlightNumber", "Airline"->"Name"]
#    | DetailsStatus: "PublicRemark"
#    ]
#   "FlightNature": "Arrival"/"Departure"
#    Arriving from: "RouteOriginAirport" ->"Name"/"City"/"Country"
    return results


if __name__=="__main__":
    tz = timezone(timedelta(hours=3))

    # Create sample datetime (example: March 25, 2026)
    date = datetime(2026, 3, 25, tzinfo=tz)

    # Create current datetime
    today = datetime.now(tz)

    payload = {
        "date": date,
        "flight_nature": "departure", # or "arrival"
        "terminal": None, # "H" "N" 'T1'
    }

    url = get_url(payload)

    response = get_req(url)

    if response is not None:
        result = get_results(response)

        with open("results.json", "w") as f:
            json.dump(result, f)
    else:
        print("failed after retries")


    pass