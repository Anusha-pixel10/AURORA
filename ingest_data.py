import requests
import os
from dotenv import load_dotenv
from db import get_connection

load_dotenv()

API_KEY = os.getenv("OCM_API_KEY");

URL = "https://api.openchargemap.io/v3/poi/"

params = {
    "key": API_KEY,
    "maxresults": 500,
    "compact": True,
    "verbose": False
}

def fetch_data():
    response = requests.get(URL, params=params)
    response.raise_for_status()
    return response.json()

def insert_data(data):
    conn =  get_connection()
    cur = conn.cursor()

    insert_query = """
        INSERT INTO stations (name, country, city, operator, power_kw, location)
        VALUES (%s, %s, %s, %s, %s,
                ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography)
    """

    for station in data:
        try:
            name = station.get("AddressInfo", {}).get("Title")
            country = station.get("AddressInfo", {}).get("Country", {}).get("Title")
            city = station.get("AddressInfo", {}).get("Town")
            operator = station.get("OperatorInfo", {}).get("Title")

            connections = station.get("Connections")
            power_kw = None
            if connections and len(connections) > 0:
                power_kw = connections[0].get("PowerKW")

            latitude = station.get("AddressInfo", {}).get("Latitude")
            longitude = station.get("AddressInfo", {}).get("Longitude")

            if latitude and longitude:
                cur.execute(insert_query, (
                    name,
                    country,
                    city,
                    operator,
                    power_kw,
                    longitude,
                    latitude
                ))

        except Exception as e:
            print("Error inserting station:", e)

    conn.commit()
    cur.close()
    conn.close()

if __name__ == "__main__":
    data = fetch_data()
    print(f"Fetched {len(data)} stations")
    insert_data(data)
    print("Insertion complete")
