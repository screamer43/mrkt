# [PATCHED:p07_main_parse_mode]
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
import asyncio, logging, os
from dotenv import load_dotenv
load_dotenv()
from aiogram import Bot, Dispatcher
from bot.handlers.common import router, init_db
import uvicorn

TOKEN=os.getenv('BOT_TOKEN','').strip()
if not TOKEN:
    TOKEN=input('Вставь токен бота от BotFather: ').strip()
if not TOKEN: raise RuntimeError('Токен не указан')

async def main():
    logging.basicConfig(level=logging.INFO)
    await init_db()
    bot=Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML)); dp=Dispatcher(); dp.include_router(router)
    config=uvicorn.Config('api:app',host='0.0.0.0',port=int(os.getenv('PORT','8000')),log_level='info')
    server=uvicorn.Server(config)
    try:
        await asyncio.gather(dp.start_polling(bot),server.serve())
    finally:
        await bot.session.close()
if __name__=='__main__': asyncio.run(main())
