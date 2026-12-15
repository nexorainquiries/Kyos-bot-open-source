import motor.motor_asyncio
from dotenv import load_dotenv
import os
import asyncio

load_dotenv()

uri = os.getenv("uri")

client = motor.motor_asyncio.AsyncIOMotorClient(uri)

db = client['kyos']