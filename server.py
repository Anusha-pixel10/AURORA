from flask import Flask, request, jsonify, render_template
from db import get_connection

app = Flask(__name__)

@app.route("/")
def index():
    return render_template("location_to_backend.html")

@app.route("/nearest")
def nearest():
    lat = request.args.get("lat")
    lng = request.args.get("lng")
    plug = request.args.get("plug")

    if not lat or not lng:
        return jsonify({"error": "lat and lng required"}), 400

    conn = get_connection()
    cur = conn.cursor()

    query = """
        SELECT
            name,
            ST_Y(location::geometry) AS latitude,
            ST_X(location::geometry) AS longitude,
            ST_Distance(
                location,
                ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
            ) / 1000 AS distance_km
        FROM stations
    """

    params = [lng, lat]

    if plug:
        query += " WHERE plugs @> ARRAY[%s]"
        params.append(plug)

    query += """
        ORDER BY location <-> ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
        LIMIT 1;
    """

    params.extend([lng, lat])

    cur.execute(query, params)
    result = cur.fetchone()

    cur.close()
    conn.close()

    if not result:
        return jsonify({
            "message": "No station found",
            "compatible": False
        })

    return jsonify({
        "name": result[0],
        "latitude": result[1],
        "longitude": result[2],
        "distance_km": round(result[3], 2),
        "compatible": True if plug else None
    })
if __name__ == "__main__":
   app.run(port=8000, debug=True)