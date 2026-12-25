from datetime import datetime, timezone
import hmac, os
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models
from ..security import (ALL_ROLES, current_user, issue_token, verify_password, verify_totp, password_hash, new_totp_secret)

router=APIRouter(prefix="/auth",tags=["Stage administrator access"])

@router.post('/login')
def login(payload: dict, db: Session=Depends(get_db)):
    username=str(payload.get('username','')).strip()
    user=db.query(models.GovernanceUser).filter_by(username=username,is_active=True).first()
    if not user or not verify_password(str(payload.get('password','')),user.password_hash) or not verify_totp(user.totp_secret,str(payload.get('otp',''))):
        raise HTTPException(401,'Invalid username, password or time-based authenticator code')
    user.last_login_at=datetime.now(timezone.utc); db.commit()
    return {'access_token':issue_token(user),'token_type':'bearer','expires_in_seconds':900,'username':user.username,'role':user.role}

@router.get('/me')
def me(user: models.GovernanceUser=Depends(current_user)):
    return {'username':user.username,'role':user.role,'is_active':user.is_active}

@router.post('/admins')
def create_admin(payload: dict, db: Session=Depends(get_db), actor: models.GovernanceUser=Depends(current_user)):
    if actor.role!='SUPER_ADMIN': raise HTTPException(403,'Only SUPER_ADMIN can provision stage administrators')
    username=str(payload.get('username','')).strip(); password=str(payload.get('temporary_password','')); role=str(payload.get('role','')).upper()
    if not username or role not in ALL_ROLES or role=='SUPER_ADMIN': raise HTTPException(400,'Provide username and a valid non-super-admin role')
    if db.query(models.GovernanceUser).filter_by(username=username).first(): raise HTTPException(409,'Username already exists')
    try: hashed=password_hash(password)
    except ValueError as e: raise HTTPException(400,str(e))
    secret=new_totp_secret(); user=models.GovernanceUser(username=username,password_hash=hashed,totp_secret=secret,role=role,is_active=True)
    db.add(user); db.commit()
    return {'username':username,'role':role,'totp_secret':secret,'provisioning_uri':f'otpauth://totp/GO-NOGO:{username}?secret={secret}&issuer=GO-NOGO&algorithm=SHA1&digits=6&period=30','warning':'Copy this authenticator secret now and store it securely. It is shown only at provisioning.'}

@router.post('/admins/{username}/disable')
def disable_admin(username: str, db: Session=Depends(get_db), actor: models.GovernanceUser=Depends(current_user)):
    if actor.role!='SUPER_ADMIN': raise HTTPException(403,'Only SUPER_ADMIN can disable administrators')
    user=db.query(models.GovernanceUser).filter_by(username=username).first()
    if not user: raise HTTPException(404,'Administrator not found')
    if user.role=='SUPER_ADMIN': raise HTTPException(400,'Use a controlled break-glass process to disable a super administrator')
    user.is_active=False; db.commit(); return {'username':username,'is_active':False}


@router.post('/bootstrap-super-admin')
def bootstrap_super_admin(
    payload: dict,
    x_bootstrap_secret: str = Header(default=''),
    db: Session = Depends(get_db),
):
    """One-time first-admin bootstrap. Remove BOOTSTRAP_ADMIN_SECRET after use."""
    configured_secret = os.getenv('BOOTSTRAP_ADMIN_SECRET', '')
    if len(configured_secret) < 32 or not hmac.compare_digest(x_bootstrap_secret, configured_secret):
        raise HTTPException(404, 'Not found')
    if db.query(models.GovernanceUser).filter_by(role='SUPER_ADMIN').first():
        raise HTTPException(409, 'A SUPER_ADMIN already exists; bootstrap is permanently closed.')

    username = str(payload.get('username', '')).strip()
    password = str(payload.get('password', ''))
    if not username or len(username) > 120:
        raise HTTPException(400, 'Provide a username (maximum 120 characters).')
    if db.query(models.GovernanceUser).filter_by(username=username).first():
        raise HTTPException(409, 'Username already exists.')
    try:
        hashed = password_hash(password)
    except ValueError as exc:
        raise HTTPException(400, str(exc))

    secret = new_totp_secret()
    user = models.GovernanceUser(
        username=username, password_hash=hashed, totp_secret=secret,
        role='SUPER_ADMIN', is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(409, 'Administrator creation could not be completed. Check whether a SUPER_ADMIN already exists.')
    return {
        'username': username,
        'role': 'SUPER_ADMIN',
        'totp_secret': secret,
        'provisioning_uri': f'otpauth://totp/Sanity%20Software:{username}?secret={secret}&issuer=Sanity%20Software&algorithm=SHA1&digits=6&period=30',
        'warning': 'Save this secret securely. It is displayed only once. Remove BOOTSTRAP_ADMIN_SECRET from Render immediately after creation.',
    }


@router.post('/rotate-bootstrap-totp')
def rotate_bootstrap_totp(
    payload: dict,
    x_bootstrap_secret: str = Header(default=''),
    db: Session = Depends(get_db),
):
    """Replace the first admin's exposed TOTP seed using the private bootstrap secret."""
    configured_secret = os.getenv('BOOTSTRAP_ADMIN_SECRET', '')
    if len(configured_secret) < 32 or not hmac.compare_digest(x_bootstrap_secret, configured_secret):
        raise HTTPException(404, 'Not found')
    username = str(payload.get('username', '')).strip()
    user = db.query(models.GovernanceUser).filter_by(username=username, role='SUPER_ADMIN', is_active=True).first()
    if not user:
        raise HTTPException(404, 'Active SUPER_ADMIN not found')
    secret = new_totp_secret()
    user.totp_secret = secret
    db.commit()
    return {
        'username': user.username,
        'role': 'SUPER_ADMIN',
        'totp_secret': secret,
        'provisioning_uri': f'otpauth://totp/Sanity%20Software:{user.username}?secret={secret}&issuer=Sanity%20Software&algorithm=SHA1&digits=6&period=30',
        'warning': 'Save this replacement secret securely. Remove BOOTSTRAP_ADMIN_SECRET from Render immediately after use.',
    }
