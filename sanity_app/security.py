"""Password + stage-scoped TOTP + signed short-lived bearer sessions."""
import base64, hashlib, hmac, json, os, secrets, struct, time
from datetime import datetime, timezone
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from .database import get_db
from . import models

TOKEN_SECRET = os.getenv("AUTH_TOKEN_SECRET", "")
if len(TOKEN_SECRET) < 32:
    # Refuse production startup/login until operator supplies a strong secret.
    TOKEN_SECRET = ""
BEARER = HTTPBearer(auto_error=False)
ROLE_BY_STAGE = {
 "USER_CUSTOMER":"USER_CUSTOMER_ADMIN", "ORIGINATING_SYSTEM":"ORIGINATING_SYSTEM_ADMIN",
 "RULE_ENGINE":"RULE_ENGINE_ADMIN", "MANAGEMENT_SYSTEM":"MANAGEMENT_SYSTEM_ADMIN",
 "INTERNAL_RISK_AUDIT":"INTERNAL_RISK_AUDIT_ADMIN",
 "EXTERNAL_INSPECTOR_AUDITOR":"EXTERNAL_AUDITOR_ADMIN",
 "LEGAL_OBLIGATION_CLOSURE":"LEGAL_COMPLIANCE_ADMIN"}
ALL_ROLES=set(ROLE_BY_STAGE.values()) | {"SUPER_ADMIN"}

def password_hash(password: str, salt: bytes|None=None) -> str:
    if len(password) < 12: raise ValueError("Password must be at least 12 characters")
    salt=salt or secrets.token_bytes(16)
    digest=hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 310000)
    return base64.urlsafe_b64encode(salt).decode()+"$"+base64.urlsafe_b64encode(digest).decode()

def verify_password(password: str, encoded: str) -> bool:
    try:
        a,b=encoded.split('$',1); salt=base64.urlsafe_b64decode(a); expected=base64.urlsafe_b64decode(b)
        actual=hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 310000)
        return hmac.compare_digest(actual, expected)
    except Exception: return False

def new_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip('=')

def totp_code(secret: str, at: int|None=None) -> str:
    key=base64.b32decode(secret + '='*((8-len(secret)%8)%8))
    counter=int((at if at is not None else time.time())//30)
    digest=hmac.new(key, struct.pack('>Q',counter), hashlib.sha1).digest()
    offset=digest[-1]&15; value=(struct.unpack('>I',digest[offset:offset+4])[0]&0x7fffffff)%1000000
    return f'{value:06d}'

def verify_totp(secret: str, code: str) -> bool:
    if not code or len(code)!=6 or not code.isdigit(): return False
    now=int(time.time())
    return any(hmac.compare_digest(totp_code(secret, now+delta),code) for delta in (-30,0,30))

def _b64(data: bytes) -> str: return base64.urlsafe_b64encode(data).decode().rstrip('=')
def issue_token(user: models.GovernanceUser) -> str:
    if not TOKEN_SECRET: raise HTTPException(503, "AUTH_TOKEN_SECRET is not configured. Set a random secret of at least 32 characters.")
    payload={"sub":user.username,"role":user.role,"exp":int(time.time())+900}
    body=_b64(json.dumps(payload,separators=(',',':')).encode())
    sig=_b64(hmac.new(TOKEN_SECRET.encode(),body.encode(),hashlib.sha256).digest())
    return body+'.'+sig

def current_user(creds: HTTPAuthorizationCredentials|None=Depends(BEARER), db: Session=Depends(get_db)):
    if not creds: raise HTTPException(401,"Sign in with password and current authenticator code")
    try:
        body,sig=creds.credentials.split('.',1)
        expected=_b64(hmac.new(TOKEN_SECRET.encode(),body.encode(),hashlib.sha256).digest())
        if not TOKEN_SECRET or not hmac.compare_digest(sig,expected): raise ValueError()
        payload=json.loads(base64.urlsafe_b64decode(body+'='*((4-len(body)%4)%4)))
        if int(payload['exp']) < int(time.time()): raise ValueError()
        user=db.query(models.GovernanceUser).filter_by(username=payload['sub'],is_active=True).first()
        if not user or user.role != payload['role']: raise ValueError()
        return user
    except Exception: raise HTTPException(401,"Invalid or expired session. Sign in again.")

def require_stage_admin(stage_name: str, user: models.GovernanceUser):
    if user.role != 'SUPER_ADMIN' and user.role != ROLE_BY_STAGE.get(stage_name):
        raise HTTPException(403, f"{user.role} is not authorised for {stage_name}. Use the assigned stage administrator account.")
