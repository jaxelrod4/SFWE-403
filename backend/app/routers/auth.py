# routers/auth.py : thin



@router.post("/login")
def login(data: schemas.LoginRequest, db: Session = Depends(get_db)):
    token = auth_service.login(db, data.username, data.password)
    return {"access_token": token}