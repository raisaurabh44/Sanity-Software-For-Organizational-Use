import getpass, secrets, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sanity_app.database import Base, engine, SessionLocal
from sanity_app import models
from sanity_app.security import password_hash, new_totp_secret
Base.metadata.create_all(bind=engine)
db=SessionLocal()
try:
    if db.query(models.GovernanceUser).filter_by(role='SUPER_ADMIN').first():
        raise SystemExit('A SUPER_ADMIN already exists. Use the signed-in admin provisioning API.')
    username=input('Initial super-admin username: ').strip()
    if not username: raise SystemExit('Username is required')
    p1=getpass.getpass('Set password (minimum 12 characters): '); p2=getpass.getpass('Confirm password: ')
    if p1!=p2: raise SystemExit('Passwords do not match')
    secret=new_totp_secret(); user=models.GovernanceUser(username=username,password_hash=password_hash(p1),totp_secret=secret,role='SUPER_ADMIN',is_active=True)
    db.add(user); db.commit()
    print('SUPER_ADMIN created:',username)
    print('Authenticator secret (add to an authenticator app; shown once):',secret)
    print('Provisioning URI: otpauth://totp/GO-NOGO:'+username+'?secret='+secret+'&issuer=GO-NOGO&algorithm=SHA1&digits=6&period=30')
    print('Store this secret securely. Never share it or commit it to source control.')
finally: db.close()
