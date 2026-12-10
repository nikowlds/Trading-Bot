from capitalcom.client_demo import Client
import os
from dotenv import load_dotenv

load_dotenv()

def create_client():
    return Client(
        api_key=os.getenv("CAP_API_KEY"),
        log=os.getenv("CAP_LOGIN"),
        pas=os.getenv("CAP_PASSWORD")
    )