from ..errors import NotificationError


class Notifier:
    def __init__(self, members, sender):
        self.members = members
        self.sender = sender

    def notify(self, member_id, message):
        member = self.members.require(member_id)
        send = getattr(self.sender, f"send_{member.channel}", None)
        if send is None:
            raise NotificationError(f"unsupported channel: {member.channel}")
        send(member.name, message)
