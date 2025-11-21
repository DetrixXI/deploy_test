from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, MappedColumn
from sqlalchemy import select, text, update, delete
from fastapi import FastAPI, Depends  # !!!не забыть!!! по факту импортим класс ФастАПИ
import uvicorn
import greenlet
from Pydantic import BaseModel, Field
from typing import Annotated

engine = create_async_engine('sqlite+aiosqlite:///books.db')

new_session = async_sessionmaker(engine, expire_on_commit = False)

app = FastAPI()

async def get_session():
    async with new_session() as session:
        yield session

#Создаем зависимость с DEPEND из FastAPI (т.е это уже та самая сессия, которая будет использоваться в ручке)
SessionDep = Annotated[AsyncSession, Depends(get_session)]


#Тут создаем МОДЕЛЬ для нашей ДБ
class Base(DeclarativeBase):#базовый класс должен наследоваться от DeclarativeBase
    pass
class BookModel(Base):#Должен наш класс наследоваться от некого базового
    __tablename__ = "books" #спец.параметр имени таблицы
    #ниже задаем имена столбцов
    id: Mapped[int] = MappedColumn(primary_key=True)#Создали ключ id, указали, что он PrK
    title: Mapped[str] #c помощью Mapped гвоорится, что столбец обязательный?
    author:Mapped[str]

#Тут создаем СХЕМЫ для валидации через Pydantic
class BookPostSchema(BaseModel):
    title: str = Field(max_length=150)
    author: str = Field(max_length=30)

class BookSchema(BookPostSchema):
    id: int

#ниже СОЗДАЕМ БД (но можно было и put....)
@app.post('/setup_database', 
          tags = ['Работа с БД'],
          summary = "Создание БД")
async def setup_datebase():#Т.е. тут запустим соединение с помощью "движка"
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)#На всякий случай, чтобы точно создавали новую БД
        await conn.run_sync(Base.metadata.create_all)#Видно, что Base то пустой класс, но он сам наследовался тоже) Потому можно metadata
        #create_all - создает все столбцы из ???
        return({"Success": True, "Message": "БД успешно создана"})

#ниже ВНОСИМ в БД
@app.post('/upload_data',
          tags = ['Работа с БД'],
          summary='Загрузка данных')
async def post_book(data: BookPostSchema, session: SessionDep):
    #на этом моменте у нас уже открыта сессия, уже готова валидация данных
    new_book = BookModel(
        title=data.title,
        author=data.author
    )
    session.add(new_book)#тут мы поменяли базу, используя sqlalchemy
    await session.commit()#а здесь уже "подтвердили" изменения, используя sqlalchemy
    return({"Success": True, "Message": "Данные в БД успешно добавлены"})

#ниже ПОЛУЧАЕМ из БД ВСЁ
@app.get('/load_all_data',
          tags = ['Работа с БД'],
          summary='Выгрузка всех данных')
async def get_book(session: SessionDep):
    request = select(BookModel)
    data = await session.execute(request)
    return data.scalars().all()

#ниже ПОЛУЧЕМ ПО ID из БД
@app.get('/load_data/{id}',
          tags = ['Работа с БД'],
          summary='Выгрузка конкретной строки')
async def get_book(id: int, session: SessionDep):
    request = select(BookModel).where(BookModel.id == id)
    data = await session.execute(request)
    return (data.scalar())

#ОБНОВЛЯЕМ данные в БД
@app.put('/update_data/{id}.{new_title}.{new_author}',
        tags=['Работа с БД'],
        summary='Изменение данных')
async def change_book(id: int, session: SessionDep, new_author: str, new_title: str):
    request = update(BookModel).where(BookModel.id == id).values(author = new_author, title = new_title)
    await session.execute(request)
    await session.commit()
    return({"OK":True, "msg": "Successfully completed"})

#УДАЛЯЕМ данные из БД
@app.delete('/delete_data/{id}', 
            tags = ['Работа с БД'],
            summary = 'Удаление данных')
async def delete_book(id: int, session: SessionDep):
    request = delete(BookModel).where(BookModel.id == id)
    await session.execute(request)
    await session.commit()
    return({"OK": True, "msg": "Successfully completed"})



if __name__ =="__main__":
    uvicorn.run("back_for_Tests_FastAPI:app", reload=True, port=1111, host='0.0.0.0')