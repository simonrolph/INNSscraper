import os
import requests
from dotenv import load_dotenv

load_dotenv()

GRAPHQL_URL = os.getenv("GRAPHQL_URL", "https://api.coreo.io/graphql")

INAPP_RECORD_QUERY = """
query INAppRecord($id: Int){
    record(id: $id){
        id
        surveyId
        data
        geometry{
            type
            coordinates
        }
        attachments{
            url
        }
        associates(where: {attributeId: 135138}){
            record{
                id
                data
                geometry{
                    type
                    coordinates
                }
                attachments{
                    url
                }
            }
        }
    }
}
"""


def get_auth_headers() -> dict:
    authorization = os.getenv("COREO_AUTHORIZATION")

    if not authorization:
        raise RuntimeError(
            "Missing COREO_AUTHORIZATION. "
            "Set COREO_AUTHORIZATION='JWT your-token-here' in your .env file."
        )

    return {
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/json",
        "Origin": "https://innsmapper.org",
        "Referer": "https://innsmapper.org/",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/148.0.0.0 Safari/537.36"
        ),
        "Authorization": authorization,
    }


def get_inns_mapper_record(record_id: int) -> dict:
    payload = {
        "query": INAPP_RECORD_QUERY,
        "variables": {
            "id": int(record_id)
        }
    }

    response = requests.post(
        GRAPHQL_URL,
        headers=get_auth_headers(),
        json=payload,
        timeout=30,
    )

    response.raise_for_status()
    result = response.json()

    if "errors" in result:
        raise RuntimeError(f"GraphQL returned errors: {result['errors']}")

    record = result.get("data", {}).get("record")

    if record is None:
        raise ValueError(f"No record returned for ID {record_id}")

    return record