import secrets
import string

# Generates a one-time temporary password candidate. It is printed only to this terminal.
alphabet = string.ascii_letters + string.digits + "!@#$%*-_"
password = "".join(secrets.choice(alphabet) for _ in range(24))
print(password)
print("\\nStore it in your approved password manager. Do not save it in source control.")
