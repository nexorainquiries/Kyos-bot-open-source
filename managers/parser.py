class Script:
    def __init__(self, template: str = ""):
        self.template = template

    @classmethod
    async def convert(cls, ctx, argument: str):
        # This method allows discord.py to convert the argument string into a Script object automatically
        return cls(template=argument)

    async def send(self, webhook, **kwargs):
        # Sends the template string as a message through the webhook
        return await webhook.send(self.template, **kwargs)

    async def edit(self, message, webhook=None):
        # Edits the given message with the template content
        return await message.edit(content=self.template)
