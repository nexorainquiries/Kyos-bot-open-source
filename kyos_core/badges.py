from discord import Member, User

def badges(self) -> list[str]:
    badges = list()

    if isinstance(self, User):
        if self.banner:
            badges.append("<:nitro:1314341889641807953>")
            badges.append("<:server_boost:1314341675874648104>")
    elif isinstance(self, Member):
        if self.premium_since:
            badges.append("<:nitro:1314341889641807953>")
            badges.append("<:server_boost:1314341675874648104>")
    if self.display_avatar.is_animated() and (not "<:nitro:1314341889641807953>" in badges):
        badges.append("<:nitro:1314341889641807953>")

    return badges


User.badges = badges
Member.badges = badges
