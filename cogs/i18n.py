# cogs/i18n.py
import os
import json
from discord.ext import commands

class I18n(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.translations: dict[str, dict[str, str]] = {}

        # Path to your locales folder
        locales_dir = os.path.join(os.path.dirname(__file__), "..", "locales")
        for fname in os.listdir(locales_dir):
            if not fname.endswith(".json"):
                continue
            lang = fname[:-5]  # strip ".json"
            path = os.path.join(locales_dir, fname)
            with open(path, encoding="utf-8") as f:
                try:
                    self.translations[lang] = json.load(f)
                except json.JSONDecodeError as e:
                    print(f"[I18n] Failed to load {fname}: {e}")

    def translate(self, key: str, lang: str = "en", **params) -> str:
        """
        Lookup `key` in the given `lang` dictionary, format with params,
        fall back to English or the key itself if missing.
        """
        # 1) Try requested language
        text = self.translations.get(lang, {}).get(key)
        # 2) Fallback to English
        if text is None:
            text = self.translations.get("en", {}).get(key)
        # 3) Fallback to key
        if text is None:
            text = key

        try:
            return text.format(**params)
        except Exception as e:
            # If formatting fails, return unformatted text
            print(f"[I18n] format error for key={key}, lang={lang}, params={params}: {e}")
            return text

async def setup(bot):
    await bot.add_cog(I18n(bot))
