from fastapi import APIRouter
from fastui import AnyComponent
from fastui import components as c
from fastui.components.display import DisplayMode
from fastui.events import GoToEvent

router = APIRouter()


def navigation():
    return c.Navbar(
        title="Universal Shop",
        title_event=GoToEvent(url="/"),
        start_links=[
            c.Link(
                components=[c.Text(text="Главная")],
                on_click=GoToEvent(url="/")
            ),
            c.Link(
                components=[c.Text(text="Каталог")],
                on_click=GoToEvent(url="/catalog")
            ),
            c.Link(
                components=[c.Text(text="Категории")],
                on_click=GoToEvent(url="/categories")
            ),
            c.Link(
                components=[c.Text(text="О нас")],
                on_click=GoToEvent(url="/about")
            ),
            c.Link(
                components=[c.Text(text="Контакты")],
                on_click=GoToEvent(url="/contacts")
            ),
        ]
    )


@router.get(
    "/api/",
    response_model=list[AnyComponent],
    response_model_exclude_none=True
)
async def home():
    return [
        c.Page(
            components=[
                navigation(),

                c.Heading(
                    text="Добро пожаловать!",
                    level=1
                ),

                c.Paragraph(
                    text="Универсальный интернет-магазин."
                ),

                c.Heading(
                    text="Популярные товары",
                    level=2
                ),

                c.Button(
                    text="Перейти в каталог",
                    on_click=GoToEvent(url="/catalog")
                )
            ]
        )
    ]