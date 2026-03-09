from dotenv import load_dotenv
from bot import main
import asyncio

load_dotenv()

if __name__ == "__main__":
    asyncio.run(main())
