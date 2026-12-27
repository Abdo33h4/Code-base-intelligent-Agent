class Sender:
    def __init__(self):
        self.outbox = []

    def send_email(self, name, message):
        self.outbox.append(("email", name, message))

    def send_sms(self, name, message):
        self.outbox.append(("sms", name, message[:160]))
