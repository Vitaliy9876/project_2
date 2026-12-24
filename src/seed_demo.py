"""Демо-наполнение VK 2.0: живые пользователи, лента, друзья и чаты.

Запускается автоматически при старте, если включена настройка ``VK20_SEED_DEMO``
(в ``start.bat`` и Docker Compose она включена по умолчанию). Повторный запуск
ничего не дублирует: проверяется наличие демо-пользователя Ксюшеньки.
"""

from __future__ import annotations

import logging
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine

from modules.auth.domain.entities import Credential, Identity, User
from modules.auth.domain.value_objects import CredentialType, IdentityType
from modules.auth.infrastructure.repositories import (
    SqlAlchemyCredentialRepository,
    SqlAlchemyIdentityRepository,
    SqlAlchemyUserRepository,
)
from modules.auth.infrastructure.security import Argon2PasswordHasher
from modules.auth.infrastructure.tables import IDENTITY_TABLE
from modules.chats.domain.entities import Chat, ChatMember, Message
from modules.chats.infrastructure.repositories import (
    SqlAlchemyChatMemberRepository,
    SqlAlchemyChatRepository,
    SqlAlchemyMessageRepository,
)
from modules.feed.domain.entities import Post, PostComment, PostLike
from modules.feed.infrastructure.repositories import (
    SqlAlchemyPostCommentRepository,
    SqlAlchemyPostLikeRepository,
    SqlAlchemyPostRepository,
)
from modules.friends.domain.entities import Friendship
from modules.friends.infrastructure.repositories import SqlAlchemyFriendshipRepository

logger = logging.getLogger(__name__)

DEMO_PASSWORD = "vk20demo"
DEMO_MARKER_EMAIL = "ksyushenka@university.ru"
DEMO_AVATARS_DIR = Path(__file__).resolve().parent / "demo_assets" / "avatars"
AVATAR_URL_PREFIX = "/media/avatars/"

# slug, имя в ленте, email для входа, сколько дней назад зарегистрировался
DEMO_USERS: tuple[tuple[str, str, str, int], ...] = (
    ("ksyushenka", "Ксюшенька", "ksyushenka@university.ru", 260),
    ("nikita", "Никита", "nikita@university.ru", 230),
    ("moneymontana", "moneymontana", "moneymontana@university.ru", 210),
    ("liza", "Лиза", "liza@university.ru", 190),
    ("bl", "bl", "bl@university.ru", 175),
    ("kristi", "Кристи", "kristi@university.ru", 160),
    ("yaroslav", "Ярослав", "yaroslav@university.ru", 150),
    ("polina", "Полина", "polina@university.ru", 140),
    ("viikkz", "viikkz", "viikkz@university.ru", 130),
    ("gurrkl", "gurrkl", "gurrkl@university.ru", 120),
    ("merleeww", "Jt's Merleeww", "merleeww@university.ru", 112),
    ("fiil", "FiIL", "fiil@university.ru", 104),
    ("vero", "Vero", "vero@university.ru", 96),
    ("vagovskiy", "Vagovskiy", "vagovskiy@university.ru", 88),
    ("silhouette", "silhouette", "silhouette@university.ru", 80),
    ("timoshk", "Тимошк", "timoshk@university.ru", 74),
    ("yana", "Яна Цыбанова", "yana@university.ru", 68),
    ("maksim", "Максим", "maksim@university.ru", 62),
    ("sanchez", "Санчез", "sanchez@university.ru", 56),
    ("ivan", "Иван Горбачев", "ivan@university.ru", 50),
    ("angelinchik", "Ангелинчик", "angelinchik@university.ru", 45),
    ("n812", "812n", "812n@university.ru", 40),
    ("aleksandr", "Александр", "aleksandr@university.ru", 35),
    ("dot", ".", "dot@university.ru", 30),
    ("krist", "Крист", "krist@university.ru", 25),
)

# автор, сколько минут назад, текст — по одной записи от каждого пользователя
DEMO_POSTS: tuple[tuple[str, int, str], ...] = (
    (
        "ksyushenka",
        12,
        "Всем привет! Кто идёт на посвящение в пятницу? Собираемся у главного корпуса "
        "в 18:00, потом все вместе в кафе 🎈",
    ),
    (
        "nikita",
        38,
        "Нашёл тихое место в библиотеке на третьем этаже с видом на парк. Идеально для "
        "подготовки к сессии, рекомендую 📚",
    ),
    (
        "moneymontana",
        74,
        "Только что с защиты курсовой по базам данных! Делюсь конспектом по нормальным "
        "формам — пишите в комментарии, скину файл 🎉",
    ),
    (
        "liza",
        128,
        "В столовой снова появились сырники! 🥞 Успевайте до двух часов, разбирают очень быстро.",
    ),
    (
        "bl",
        185,
        "Ищем ещё одного человека в команду на хакатон в эти выходные. Пишем на Python, идея — "
        "сервис для студенческих обменов. Кто с нами?",
    ),
    (
        "kristi",
        250,
        "Закат с крыши общежития сегодня просто невероятный 🌅 Приходите смотреть всей общагой.",
    ),
    (
        "yaroslav",
        325,
        "Пробежал 7 км вокруг кампуса утром — погода шепчет. Может, устроим совместную "
        "пробежку в субботу? 🏃",
    ),
    (
        "polina",
        410,
        "Открыла для себя кофейню на углу рядом с корпусом: раф с лавандой и очень уютные окна. "
        "Теперь там моя вторая библиотека ☕",
    ),
    (
        "viikkz",
        505,
        "Собрал подборку бесплатных лекций по фотографии для всех, кто хочет научиться снимать "
        "на телефон. Ссылку оставлю в комментариях.",
    ),
    (
        "gurrkl",
        610,
        "Напоминаю: завтра в 15:00 консультация по матанализу в 312 аудитории. Приходите с "
        "вопросами!",
    ),
    (
        "merleeww",
        720,
        "В арт-пространстве корпуса открылась выставка студенческих работ. Там есть и мои "
        "акварели — загляните, если будет время ❤️",
    ),
    (
        "fiil",
        840,
        "Обмен книгами в библиотеке продолжается: принёс пару романов и забрал сборник "
        "рассказов. Отличная идея!",
    ),
    (
        "vero",
        960,
        "Кто-нибудь уже разобрался с расписанием на следующий семестр? Скиньте, пожалуйста, "
        "актуальную версию в комментарии 🙏",
    ),
    (
        "vagovskiy",
        1090,
        "Собрали команду на мини-футбол по четвергам. Нужен ещё один вратарь — пишите в личку ⚽",
    ),
    (
        "silhouette",
        1230,
        "Ночная сессия в коворкинге — это отдельный вид медитации. Кто со мной завтра после "
        "пар? 💻",
    ),
    (
        "timoshk",
        1380,
        "Нашёл в библиотеке старый сборник задач по физике с пометками прошлых лет. Некоторые "
        "решения просто шедевр 😄",
    ),
    (
        "yana",
        1540,
        "Девочки, кто хочет на йогу в субботу утром? Есть два свободных места в студии рядом "
        "с кампусом 🧘‍♀️",
    ),
    (
        "maksim",
        1710,
        "Вчера наконец-то доделал свой сайт-портфолио! Если кому нужно помочь с оформлением "
        "курсовой — обращайтесь!",
    ),
    (
        "sanchez",
        1890,
        "В столовой новое меню: попробовал пасту с курицей — неожиданно вкусно. Рекомендую 👍",
    ),
    (
        "ivan",
        2080,
        "Напоминаю про встречу дискуссионного клуба в четверг, обсудим современное образование. "
        "Ауд. 215, 17:30.",
    ),
    (
        "angelinchik",
        2280,
        "Сделала ламинирование ресниц — они стали заметно длиннее, красиво загнутыми и "
        "ухоженными! ✨ Мастер сказала, что эффект держится около месяца, главное — не тереть "
        "глаза и не пользоваться водостойкой тушью. Теперь утром можно обойтись без туши, "
        "я в восторге 💁‍♀️",
    ),
    (
        "n812",
        2490,
        "Кто знает, где можно распечатать цветные слайды рядом с корпусом? Нужно к завтрашней "
        "защите.",
    ),
    (
        "aleksandr",
        2710,
        "Сходил на лекцию приглашённого разработчика — очень вдохновляет. Особенно про то, как "
        "строить большие проекты.",
    ),
    (
        "dot",
        2940,
        "Тихий вечер, чай и хорошая книга — лучший план на сегодня 📖",
    ),
    (
        "krist",
        3180,
        "Собираем плейлист для поездки на природу в выходные. Кидайте свои любимые треки в "
        "комментарии 🎧",
    ),
)

# Наборы смещений для лайков: для каждого поста выбираются следующие пользователи
# по кругу, поэтому автор никогда не лайкает сам себя и у всех записей есть отклик.
LIKE_OFFSET_SETS: tuple[tuple[int, ...], ...] = (
    (1, 3, 5, 8, 13, 21),
    (1, 2, 4, 7, 11, 17, 23),
    (1, 3, 6, 10, 15, 20),
    (2, 4, 9, 14, 22),
    (1, 2, 5, 12, 19, 24),
)

# Пост Ангелинчика про ламинирование ресниц — самый популярный в ленте:
# его лайкают все остальные 24 пользователя.
SPECIAL_LIKE_OFFSETS: dict[int, tuple[int, ...]] = {
    20: tuple(range(1, 25)),
}

# индекс поста -> (автор комментария, через сколько минут, текст)
DEMO_COMMENTS: dict[int, tuple[tuple[str, int, str], ...]] = {
    0: (
        ("nikita", 3, "Я в деле! Во сколько собираемся?"),
        ("liza", 5, "Обязательно приду 🎉"),
        ("moneymontana", 8, "Забронирую столик в кафе на 20:00"),
    ),
    1: (
        ("ksyushenka", 5, "О, надо проверить это место, спасибо!"),
        ("yaroslav", 9, "Третий этаж — лучшее место в библиотеке 📚"),
        ("polina", 15, "А там есть розетки?"),
    ),
    2: (
        ("liza", 4, "Конспект очень выручил, спасибо! 🙌"),
        ("ksyushenka", 8, "Поздравляю с защитой! 🎉"),
        ("nikita", 12, "Можно тоже файл? Готовлюсь к пересдаче)"),
    ),
    3: (
        ("bl", 4, "Уже бегу 🏃"),
        ("kristi", 9, "Сырники — это святое)"),
        ("ksyushenka", 14, "Возьми мне парочку, пожалуйста!"),
    ),
    4: (
        ("yaroslav", 6, "Я в деле! Что по срокам?"),
        ("sanchez", 12, "Интересная тема, расскажи подробнее в личке"),
        ("moneymontana", 18, "Могу помочь с презентацией"),
    ),
    5: (
        ("polina", 7, "Очень красиво! Надо тоже подняться"),
        ("vero", 13, "Это вид с восточной стороны?"),
        ("ksyushenka", 20, "Следующий закат смотрим вместе 🌅"),
    ),
    6: (
        ("nikita", 8, "Я за! Во сколько стартуем?"),
        ("polina", 16, "Если в 8 утра, то я пас 😅"),
        ("bl", 24, "Давно хотел возобновить пробежки"),
    ),
    7: (
        ("liza", 9, "Обязательно зайду, спасибо за наводку!"),
        ("maksim", 17, "Раф с лавандой — топ"),
        ("ksyushenka", 26, "Возьми меня с собой как-нибудь ☕"),
    ),
    8: (
        ("merleeww", 10, "Спасибо, очень полезно!"),
        ("gurrkl", 19, "Скинь ссылку, пожалуйста"),
        ("silhouette", 28, "Особенно про портретный свет зашло"),
    ),
    9: (
        ("ksyushenka", 10, "Спасибо, что напомнила!"),
        ("ivan", 20, "Буду обязательно"),
        ("timoshk", 30, "А консультация в 312 или в 315?"),
    ),
    10: (
        ("angelinchik", 12, "Обязательно загляну!"),
        ("n812", 22, "Очень атмосферная выставка"),
        ("ksyushenka", 35, "Твои акварели — огонь ❤️"),
    ),
    11: (
        ("liza", 12, "Классная инициатива, тоже принесу книги"),
        ("vero", 24, "Обожаю такие обмены!"),
        ("yana", 36, "Можно принести учебники или только художественную литературу?"),
    ),
    12: (
        ("nikita", 14, "Я скинул актуальное расписание в общий чат"),
        ("moneymontana", 25, "Спасибо, тоже искала!"),
        ("ksyushenka", 38, "Оно вроде в 412 кабинете висит"),
    ),
    13: (
        ("sanchez", 15, "Я могу встать в ворота!"),
        ("ivan", 28, "В четверг после пар свободен"),
        ("nikita", 40, "Позовите на игру поболеть 😄"),
    ),
    14: (
        ("maksim", 15, "Я с тобой! Во сколько?"),
        ("angelinchik", 30, "Возьмите меня, пожалуйста 🙌"),
        ("bl", 45, "Коворкинг после 20:00 самый уютный"),
    ),
    15: (
        ("gurrkl", 18, "Это же раритет! Где нашёл?"),
        ("aleksandr", 32, "Сфоткай пару страниц, интересно посмотреть"),
        ("ksyushenka", 48, "В библиотеке такие находки — лучшее 😄"),
    ),
    16: (
        ("polina", 18, "Я хочу! Запиши меня"),
        ("angelinchik", 35, "И меня тоже, если можно 🧘‍♀️"),
        ("liza", 50, "Давно собиралась попробовать йогу"),
    ),
    17: (
        ("ivan", 20, "Круто! Покажешь проект?"),
        ("dot", 36, "Молодец, поздравляю!"),
        ("viikkz", 52, "Если нужна помощь с дизайном — пиши"),
    ),
    18: (
        ("liza", 22, "Надо попробовать, спасибо!"),
        ("fiil", 40, "А цена как в прошлом семестре?"),
        ("krist", 58, "Паста реально топ, подтверждаю"),
    ),
    19: (
        ("aleksandr", 24, "Приду, тема интересная"),
        ("vero", 44, "Можно прийти без регистрации?"),
        ("ksyushenka", 60, "Постараюсь успеть после пар"),
    ),
    20: (
        ("silhouette", 25, "Выглядит шикарно! Покажи фото до и после ✨"),
        ("yana", 46, "Ого, тоже давно хочу на ламинирование ресниц! Сколько по времени делается?"),
        ("ksyushenka", 64, "Теперь ресницы как из рекламы 😍 Расскажи, куда ходила?"),
    ),
    21: (
        ("dot", 28, "В коворкинге на первом этаже есть принтер"),
        ("ivan", 50, "В библиотеке ещё можно, но очередь"),
        ("maksim", 70, "Скинь файл заранее, помогу с вёрсткой"),
    ),
    22: (
        ("nikita", 30, "Очень вдохновляющая лекция была"),
        ("timoshk", 52, "Жаль, не смог прийти — будет запись?"),
        ("moneymontana", 75, "Мне тоже понравилось, особенно про команду"),
    ),
    23: (
        ("ksyushenka", 30, "Идеальный план на вечер 📖"),
        ("fiil", 55, "Что читаешь?"),
        ("merleeww", 80, "Чай и книга — лучшее сочетание"),
    ),
    24: (
        ("bl", 35, "Добавь что-нибудь бодрое из инди!"),
        ("yaroslav", 60, "Уже кидаю пару треков 🎧"),
        ("liza", 85, "Обязательно поделись готовым плейлистом"),
    ),
}

# Подтверждённые друзья (пары slug'ов)
DEMO_FRIENDSHIPS: tuple[tuple[str, str], ...] = (
    ("ksyushenka", "nikita"),
    ("ksyushenka", "moneymontana"),
    ("ksyushenka", "liza"),
    ("ksyushenka", "bl"),
    ("ksyushenka", "kristi"),
    ("ksyushenka", "angelinchik"),
    ("nikita", "yaroslav"),
    ("nikita", "polina"),
    ("moneymontana", "viikkz"),
    ("liza", "gurrkl"),
    ("bl", "merleeww"),
    ("kristi", "fiil"),
    ("yaroslav", "vero"),
    ("polina", "vagovskiy"),
    ("viikkz", "silhouette"),
    ("gurrkl", "timoshk"),
    ("merleeww", "yana"),
    ("fiil", "maksim"),
    ("vero", "sanchez"),
    ("vagovskiy", "ivan"),
    ("silhouette", "angelinchik"),
    ("timoshk", "n812"),
    ("yana", "aleksandr"),
    ("maksim", "dot"),
    ("sanchez", "krist"),
    ("dot", "angelinchik"),
)


def _copy_demo_avatar(media_dir: Path, slug: str) -> str | None:
    source = next(DEMO_AVATARS_DIR.glob(f"{slug}.*"), None)
    if source is None:
        return None
    target_dir = media_dir / "avatars"
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"demo_{slug}{source.suffix.lower()}"
    shutil.copyfile(source, target_dir / filename)
    return f"{AVATAR_URL_PREFIX}{filename}"


async def seed_demo_data(engine: AsyncEngine, media_dir: Path) -> None:
    """Наполняет пустую демо-базу пользователями, записями, дружбой и чатами."""

    async with engine.begin() as connection:
        marker = await connection.execute(
            select(IDENTITY_TABLE.c.id).where(
                IDENTITY_TABLE.c.type == IdentityType.EMAIL.value,
                IDENTITY_TABLE.c.identifier == DEMO_MARKER_EMAIL,
            )
        )
        if marker.first() is not None:
            return

        now = datetime.now(UTC)
        users_repo = SqlAlchemyUserRepository(connection)
        identities_repo = SqlAlchemyIdentityRepository(connection)
        credentials_repo = SqlAlchemyCredentialRepository(connection)
        posts_repo = SqlAlchemyPostRepository(connection)
        likes_repo = SqlAlchemyPostLikeRepository(connection)
        comments_repo = SqlAlchemyPostCommentRepository(connection)
        friendships_repo = SqlAlchemyFriendshipRepository(connection)
        chats_repo = SqlAlchemyChatRepository(connection)
        members_repo = SqlAlchemyChatMemberRepository(connection)
        messages_repo = SqlAlchemyMessageRepository(connection)

        password_hash = Argon2PasswordHasher().hash(DEMO_PASSWORD)
        user_ids: dict[str, UUID] = {}

        for slug, display_name, email, days_ago in DEMO_USERS:
            user = User.create(
                display_name=display_name,
                now=now - timedelta(days=days_ago),
            )
            avatar_url = _copy_demo_avatar(media_dir, slug)
            if avatar_url is not None:
                user.change_avatar(avatar_url)
            identity = Identity.create(
                user_id=user.id,
                identity_type=IdentityType.EMAIL,
                identifier=email,
            )
            credential = Credential.create(
                user_id=user.id,
                credential_type=CredentialType.PASSWORD,
                secret=password_hash,
            )
            await users_repo.add(user)
            await identities_repo.add(identity)
            await credentials_repo.add(credential)
            user_ids[slug] = user.id

        post_records: list[Post] = []
        for author_slug, minutes_ago, text in DEMO_POSTS:
            post = Post.create(
                author_id=user_ids[author_slug],
                text=text,
                now=now - timedelta(minutes=minutes_ago),
            )
            await posts_repo.add(post)
            post_records.append(post)

        users_count = len(DEMO_USERS)
        for index, post in enumerate(post_records):
            minutes_ago = DEMO_POSTS[index][1]
            liker_offsets = SPECIAL_LIKE_OFFSETS.get(
                index,
                LIKE_OFFSET_SETS[index % len(LIKE_OFFSET_SETS)],
            )
            for offset in liker_offsets:
                liker_slug = DEMO_USERS[(index + offset) % users_count][0]
                await likes_repo.add(
                    PostLike.create(
                        post_id=post.id,
                        user_id=user_ids[liker_slug],
                        now=now - timedelta(minutes=max(minutes_ago - 3, 1)),
                    )
                )

        for index, comment_specs in DEMO_COMMENTS.items():
            post = post_records[index]
            for author_slug, minutes_after, text in comment_specs:
                await comments_repo.add(
                    PostComment.create(
                        post_id=post.id,
                        author_id=user_ids[author_slug],
                        text=text,
                        now=post.created_at + timedelta(minutes=minutes_after),
                    )
                )

        for first_slug, second_slug in DEMO_FRIENDSHIPS:
            requested_at = now - timedelta(days=45)
            friendship = Friendship.create_request(
                requester_id=user_ids[first_slug],
                addressee_id=user_ids[second_slug],
                now=requested_at,
            )
            friendship.accept(
                user_ids[second_slug],
                now=requested_at + timedelta(hours=5),
            )
            await friendships_repo.add(friendship)

        # Живые заявки в друзья для аккаунта Ксюшеньки: входящая от viikkz и исходящая к Яне.
        incoming = Friendship.create_request(
            requester_id=user_ids["viikkz"],
            addressee_id=user_ids["ksyushenka"],
            now=now - timedelta(hours=4),
        )
        await friendships_repo.add(incoming)
        outgoing = Friendship.create_request(
            requester_id=user_ids["ksyushenka"],
            addressee_id=user_ids["yana"],
            now=now - timedelta(hours=1),
        )
        await friendships_repo.add(outgoing)

        async def add_chat(
            chat: Chat,
            member_slugs: tuple[str, ...],
            messages: tuple[tuple[str, datetime, str], ...],
        ) -> None:
            await chats_repo.add(chat)
            await members_repo.add_many(
                tuple(
                    ChatMember.create(
                        chat_id=chat.id,
                        user_id=user_ids[slug],
                        now=chat.created_at,
                    )
                    for slug in member_slugs
                )
            )
            last_time = chat.created_at
            for sender_slug, sent_at, text in messages:
                message = Message.create(
                    chat_id=chat.id,
                    sender_id=user_ids[sender_slug],
                    text=text,
                    now=sent_at,
                )
                await messages_repo.add(message)
                last_time = sent_at
            chat.touch(now=last_time)
            await chats_repo.update(chat)

        ksyusha_nikita_start = now - timedelta(days=2, hours=1)
        await add_chat(
            Chat.create_direct(
                user_a_id=user_ids["ksyushenka"],
                user_b_id=user_ids["nikita"],
                now=ksyusha_nikita_start,
            ),
            ("ksyushenka", "nikita"),
            (
                ("ksyushenka", ksyusha_nikita_start, "Привет! Ты ведь готовишься к матанализу?"),
                (
                    "nikita",
                    ksyusha_nikita_start + timedelta(minutes=3),
                    "Привет! Да, как раз повторяю интегралы. Могу скинуть свои конспекты",
                ),
                (
                    "ksyushenka",
                    ksyusha_nikita_start + timedelta(minutes=6),
                    "Было бы супер! Давай встретимся в библиотеке завтра в 14:00?",
                ),
                (
                    "nikita",
                    ksyusha_nikita_start + timedelta(minutes=9),
                    "Договорились, займу столик на третьем этаже 😉",
                ),
            ),
        )

        ksyusha_liza_start = now - timedelta(hours=5)
        await add_chat(
            Chat.create_direct(
                user_a_id=user_ids["ksyushenka"],
                user_b_id=user_ids["liza"],
                now=ksyusha_liza_start,
            ),
            ("ksyushenka", "liza"),
            (
                (
                    "liza",
                    ksyusha_liza_start,
                    "Ксюш, привет! Ты видела, что в пятницу посвящение?",
                ),
                (
                    "ksyushenka",
                    ksyusha_liza_start + timedelta(minutes=2),
                    "Привет! Да, уже собираюсь идти 🎉",
                ),
                (
                    "liza",
                    ksyusha_liza_start + timedelta(minutes=4),
                    "Отлично, тогда увидимся у корпуса!",
                ),
            ),
        )

        ksyusha_money_start = now - timedelta(hours=9)
        await add_chat(
            Chat.create_direct(
                user_a_id=user_ids["ksyushenka"],
                user_b_id=user_ids["moneymontana"],
                now=ksyusha_money_start,
            ),
            ("ksyushenka", "moneymontana"),
            (
                (
                    "moneymontana",
                    ksyusha_money_start,
                    "Привет! Скинь, пожалуйста, конспект по нормальным формам 🙏",
                ),
                (
                    "ksyushenka",
                    ksyusha_money_start + timedelta(minutes=4),
                    "Привет! Сейчас найду и отправлю",
                ),
                (
                    "moneymontana",
                    ksyusha_money_start + timedelta(minutes=7),
                    "Спасибо огромное, выручила!",
                ),
            ),
        )

        angelina_ksyusha_start = now - timedelta(hours=3)
        await add_chat(
            Chat.create_direct(
                user_a_id=user_ids["ksyushenka"],
                user_b_id=user_ids["angelinchik"],
                now=angelina_ksyusha_start,
            ),
            ("ksyushenka", "angelinchik"),
            (
                (
                    "angelinchik",
                    angelina_ksyusha_start,
                    "Ксюш, привет! Спасибо, что оценила ламинирование 😊",
                ),
                (
                    "ksyushenka",
                    angelina_ksyusha_start + timedelta(minutes=2),
                    "Привет! Выглядит правда супер, уже думаю записаться",
                ),
                (
                    "angelinchik",
                    angelina_ksyusha_start + timedelta(minutes=5),
                    "Скину контакт мастера, если решишься ✨",
                ),
            ),
        )

        group_start = now - timedelta(days=3)
        await add_chat(
            Chat.create_group(
                owner_id=user_ids["ksyushenka"],
                title="Проект по базам данных",
                member_ids=[
                    user_ids["moneymontana"],
                    user_ids["nikita"],
                    user_ids["bl"],
                    user_ids["angelinchik"],
                ],
                now=group_start,
            ),
            ("ksyushenka", "moneymontana", "nikita", "bl", "angelinchik"),
            (
                (
                    "ksyushenka",
                    group_start,
                    "Привет, команда! Собираемся обсудить проект по БД",
                ),
                (
                    "moneymontana",
                    group_start + timedelta(minutes=4),
                    "Я сделала ER-диаграмму, вечером залью в общий доступ",
                ),
                (
                    "bl",
                    group_start + timedelta(minutes=9),
                    "Отлично! Я тогда беру на себя API и запросы",
                ),
                (
                    "nikita",
                    group_start + timedelta(minutes=12),
                    "А я напишу тесты и помогу с миграциями 👍",
                ),
                (
                    "ksyushenka",
                    group_start + timedelta(minutes=20),
                    "Супер, тогда встречаемся завтра после пар в коворкинге",
                ),
            ),
        )

        hackathon_start = now - timedelta(days=1, hours=6)
        await add_chat(
            Chat.create_group(
                owner_id=user_ids["sanchez"],
                title="Хакатон выходного дня",
                member_ids=[user_ids["nikita"], user_ids["yaroslav"], user_ids["ivan"]],
                now=hackathon_start,
            ),
            ("sanchez", "nikita", "yaroslav", "ivan"),
            (
                (
                    "sanchez",
                    hackathon_start,
                    "Ребята, регистрация на хакатон открыта, успейте до вечера!",
                ),
                (
                    "nikita",
                    hackathon_start + timedelta(minutes=5),
                    "Уже зарегистрировался, команда «Ctrl+Alt+Defeat» в сборе?",
                ),
                (
                    "yaroslav",
                    hackathon_start + timedelta(minutes=11),
                    "Я с вами! Придумал пару идей для презентации",
                ),
                (
                    "ivan",
                    hackathon_start + timedelta(minutes=18),
                    "Отлично, тогда в 18:00 созвон",
                ),
            ),
        )

    logger.info(
        "Демо-данные VK 2.0 добавлены: %s пользователей, %s записей, чаты и друзья",
        len(DEMO_USERS),
        len(DEMO_POSTS),
    )
