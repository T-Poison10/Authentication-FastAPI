import os
from dotenv import load_dotenv
load_dotenv()
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from fastapi.middleware.cors import CORSMiddleware
from .db import Base, engine, SessionLocal
from .models import User, OneTimeToken, EmailOTP
from .schemas import SignupIn, LoginPasswordIn, EmailOnly, OTPVerifyIn, TokenOut
from .utils import hash_password, verify_password, create_jwt, create_one_time_token, create_otp_code, magic_link_url, verify_link_url
from .emailer import send_email
from .auth import get_current_email



SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
FROM_EMAIL = os.getenv("FROM_EMAIL", SMTP_USERNAME)

app = FastAPI(title="Mail Authentication Demo", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/signup", status_code=201)
def signup(payload: SignupIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if user:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(email=payload.email, password_hash=hash_password(
        payload.password), is_verified=False)
    db.add(user)
    db.commit()

    token = create_one_time_token()
    ott = OneTimeToken(
        email=payload.email,
        token=token,
        purpose="verify",
        expires_at=datetime.utcnow() + timedelta(minutes=30),
        used=False,
    )
    db.add(ott)
    db.commit()

    link = verify_link_url(token)
    send_email(payload.email, "Verify your email",
               f"Click to verify: {link}\nThis link expires in 30 minutes.")
    return {"message": "Signup successful. Check your email for verification link."}


@app.get("/verify")
def verify_email(token: str = Query(...), db: Session = Depends(get_db)):
    ott = db.query(OneTimeToken).filter(OneTimeToken.token ==
                                        token, OneTimeToken.purpose == "verify").first()
    if not ott or ott.used or ott.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    user = db.query(User).filter(User.email == ott.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_verified = True
    ott.used = True
    db.commit()
    return {"message": "Email verified. You can now log in."}


@app.post("/login/password", response_model=TokenOut)
def login_password(payload: LoginPasswordIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()

    if not user:
        print(f"DEBUG: User not found for email: {payload.email}")
        raise HTTPException(status_code=401, detail="Invalid credentials")

    print(f"DEBUG: Stored password hash: {user.password_hash}")
    print(f"DEBUG: Input password: {payload.password}")
    print(f"DEBUG: Password hash is None: {user.password_hash is None}")

    password_valid = verify_password(
        payload.password, user.password_hash or "")
    print(f"DEBUG: Password valid: {password_valid}")
    print(f"DEBUG: User verified: {user.is_verified}")

    if not password_valid:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user.is_verified:
        raise HTTPException(status_code=401, detail="Email not verified")

    token = create_jwt(user.email)
    return {"access_token": token}


@app.get("/debug/clear-all-data")
@app.post("/debug/clear-all-data")
def clear_all_data(db: Session = Depends(get_db)):
    """Clear all data from all tables - USE WITH CAUTION"""
    try:
        db.query(EmailOTP).delete()
        db.query(OneTimeToken).delete()
        db.query(User).delete()

        db.commit()
        return {"message": "All data cleared successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500, detail=f"Error clearing data: {str(e)}")


@app.post("/debug/verify-user")
def verify_user_debug(email: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_verified = True
    db.commit()
    return {"message": f"User {email} is now verified"}


@app.post("/debug/reset-password")
def reset_password_debug(email: str, new_password: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.password_hash = hash_password(new_password)
    db.commit()
    return {"message": f"Password reset for {email}"}


@app.post("/login/magic/request")
def request_magic_link(payload: EmailOnly, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        user = User(email=payload.email, password_hash=None, is_verified=True)
        db.add(user)
        db.commit()
    token = create_one_time_token()
    ott = OneTimeToken(
        email=payload.email,
        token=token,
        purpose="magic",
        expires_at=datetime.utcnow() + timedelta(minutes=15),
        used=False,
    )
    db.add(ott)
    db.commit()
    link = magic_link_url(token)
    send_email(payload.email, "Your magic sign-in link",
               f"Click to sign in: {link}\nThis link expires in 15 minutes and is single-use.")
    return {"message": "Magic link sent. Check your email."}


@app.get("/login/magic/consume", response_model=TokenOut)
def consume_magic_link(token: str = Query(...), db: Session = Depends(get_db)):
    ott = db.query(OneTimeToken).filter(OneTimeToken.token ==
                                        token, OneTimeToken.purpose == "magic").first()
    if not ott or ott.used or ott.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Invalid or expired link")
    user = db.query(User).filter(User.email == ott.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    ott.used = True
    db.commit()
    jwt_token = create_jwt(user.email)
    return {"access_token": jwt_token}

# Update the OTP request endpoint to use 'code' instead of 'otp'


@app.post("/login/otp/request")
def request_otp(payload: EmailOnly, db: Session = Depends(get_db)):
    # Generate a 6-digit OTP code
    otp_code = create_otp_code()

    # Store in database using 'code' field (not 'otp')
    now = datetime.utcnow()
    db_otp = EmailOTP(
        email=payload.email,
        code=otp_code,  # Changed from 'otp' to 'code'
        expires_at=now + timedelta(minutes=5),
        used=False
    )
    db.add(db_otp)
    db.commit()

    # Send email
    send_email(
        payload.email,
        "Your OTP verification code",
        f"Your verification code is: {otp_code}\nThis code expires in 5 minutes."
    )

    print(f"DEBUG: OTP code {otp_code} sent to {payload.email}")

    return {"message": "OTP sent successfully"}


@app.post("/login/otp/verify", response_model=TokenOut)
def verify_otp(payload: OTPVerifyIn, db: Session = Depends(get_db)):
    # Find the OTP using 'code' field
    otp = db.query(EmailOTP).filter(
        EmailOTP.email == payload.email,
        EmailOTP.code == payload.otp,  # Changed from 'otp' to 'code'
        EmailOTP.used == False,
        EmailOTP.expires_at > datetime.utcnow()
    ).first()

    if not otp:
        # Check if OTP expired
        expired_otp = db.query(EmailOTP).filter(
            EmailOTP.email == payload.email,
            EmailOTP.code == payload.otp,  # Changed from 'otp' to 'code'
            EmailOTP.used == False,
            EmailOTP.expires_at <= datetime.utcnow()
        ).first()

        if expired_otp:
            raise HTTPException(
                status_code=400, detail="OTP code has expired. Please request a new one.")

        # Check if OTP was used
        used_otp = db.query(EmailOTP).filter(
            EmailOTP.email == payload.email,
            EmailOTP.code == payload.otp,  # Changed from 'otp' to 'code'
            EmailOTP.used == True
        ).first()

        if used_otp:
            raise HTTPException(
                status_code=400, detail="OTP code has already been used.")

        raise HTTPException(status_code=400, detail="Invalid OTP code")

    # Mark OTP as used
    otp.used = True
    db.commit()

    # Create JWT token
    jwt_token = create_jwt(payload.email)

    return {"access_token": jwt_token}


@app.get("/debug/recreate-db")
def recreate_database():
    """Drop all tables and recreate them with current schema"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return {"message": "Database recreated successfully"}


@app.get("/me")
def me(email: str = Depends(get_current_email)):
    return {"email": email, "message": "You are authenticated."}


app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
