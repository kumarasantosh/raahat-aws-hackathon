"""Opt-in Amazon Location lookup. Only replace low-confidence demo estimates."""

import os


def geocode(rows, client=None):
    if client is None:
        import boto3

        client = boto3.client(
            "geo-places", region_name=os.getenv("LOCATION_REGION", "ap-south-1")
        )
    for row in rows:
        if (row.geocodeConfidence or 0) > 0.2:
            continue
        response = client.geocode(
            QueryText=f"{row.name}, Delhi, India",
            MaxResults=1,
            BiasPosition=[77.22, 28.63],
            Filter={"IncludeCountries": ["IND"]},
            IntendedUse="Storage",
        )
        for result in response["ResultItems"]:
            lng, lat = result["Position"]
            score = result.get("MatchScores", {}).get("Overall", 0)
            if 28.4 <= lat <= 28.9 and 76.8 <= lng <= 77.4 and score >= 0.7:
                row.lat, row.lng, row.geocodeConfidence = lat, lng, score
