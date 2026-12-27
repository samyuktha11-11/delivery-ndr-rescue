"""Small asynchronous client for the Delivery TMS sandbox."""
import os
import httpx
from dotenv import load_dotenv

load_dotenv()


class TMSClient:
    def __init__(self):
        self.base_url = os.getenv("TMS_BASE_URL", "https://d2fx6o52qv8n2b.cloudfront.net").rstrip("/")
        self.api_key = os.getenv("TMS_API_KEY", "").strip()
        if not self.api_key:
            raise ValueError("TMS_API_KEY is missing. Add it to your .env file.")
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    async def request(self, method: str, endpoint: str, *, params=None, json=None):
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0)) as client:
            response = await client.request(
                method, url, headers=self.headers, params=params, json=json
            )
            response.raise_for_status()
            if response.status_code == 204 or not response.content:
                return {"success": True}
            return response.json()

    async def get(self, endpoint: str, params=None):
        return await self.request("GET", endpoint, params=params)

    async def post(self, endpoint: str, data: dict):
        return await self.request("POST", endpoint, json=data)
