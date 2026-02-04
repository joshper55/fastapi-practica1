from fastapi import FastAPI, Depends, Query, HTTPException
from typing import Optional, Annotated
from sqlmodel import Field, Session, create_engine, select, SQLModel

url_connection = 'mysql+pymysql://root:1234@localhost:3306/test'
engine = create_engine(url_connection)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session

session_dep = Annotated[Session, Depends(get_session)]

#Models
class HeroBase(SQLModel):
    name: str = Field(index=True)
    age: int = Field(default=None, index=True)

class Hero(HeroBase, table = True):
    id: int = Field(default= None, primary_key=True)
    secret_name: str

class HeroPublic(HeroBase):
    id:int

class HeroCreate(HeroBase):
    secret_name: str

class HeroUpdate(HeroBase):
    name: Optional[str] = None
    age: Optional[int] = None
    secret_name: Optional[str] = None

app = FastAPI()

@app.get('/')
def root():
    return {'message': 'Hello World'}

@app.on_event('startup')
def on_startup():
    create_db_and_tables()

@app.post("/heroes/", response_model=HeroPublic)
def create_hero(hero: HeroCreate, session: session_dep):
    db_hero = Hero.model_validate(hero)
    session.add(db_hero)
    session.commit()
    session.refresh(db_hero)
    return db_hero

@app.get("/heroes/", response_model= list[HeroPublic])
def read_heroes(
    session: session_dep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
):
    heroes = session.exec(select(Hero).offset(offset).limit(limit)).all()
    return heroes

@app.get("/heroes/{hero_id}", response_model=HeroPublic)
def read_heroe_by_id(hero_id:int, session: session_dep):
    hero = session.get(Hero, hero_id)
    if not hero:
        raise HTTPException(status_code=404, detail="Hero not found")
    return hero

@app.patch("/heroes/{hero_id}", response_model=HeroPublic)
def update_hero(hero_id: int, hero: HeroUpdate, session: session_dep):
    hero_db = session.get(Hero, hero_id)
    if not hero_db:
        raise HTTPException(status_code=404, detail="Hero not found")

    hero_data = hero.model_dump(exclude_unset=True)

    for key, value in hero_data.items():
        setattr(hero_db, key, value)

    session.add(hero_db)
    session.commit()
    session.refresh(hero_db)
    return hero_db


@app.delete("/heroes/{hero_id}")
def delete_hero(hero_id: int, session: session_dep):
    hero = session.get(Hero, hero_id)
    if not hero:
        raise HTTPException(status_code = 404, detail = "Hero not found")
    session.delete(hero)
    session.commit()
    return {"ok": True}
