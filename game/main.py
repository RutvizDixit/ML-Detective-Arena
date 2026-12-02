"""
ML DETECTIVE ARENA - Crack the Case, Identify the Learning!

An educational classification game: players read a short real-world case and
decide whether it is Supervised, Unsupervised or Reinforcement Learning.
(The game does not train any machine learning model.)

File layout
  1. Window and design system (colours, fonts)
  2. Game settings and state
  3. Question bank and Gemini integration   (unchanged from the original)
  4. Game logic                              (no drawing code)
  5. UI toolkit (text, cards, buttons, icons)
  6. Screens: menu, setup, loading, game, results
  7. Event handling and main loop
"""

import pygame
import sys
import os
import json
import math
import random
import asyncio
import urllib.request
import urllib.error

pygame.init()

# ==================================================
# WINDOW AND DESIGN SYSTEM
# ==================================================

WIDTH, HEIGHT = 1050, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("ML Detective Arena")

# Palette: white / light grey base, orange primary accent, navy secondary
BG = (246, 248, 252)
WHITE = (255, 255, 255)
NAVY = (20, 40, 86)
ORANGE = (242, 124, 28)
ORANGE_DARK = (218, 102, 12)
ORANGE_PRESS = (192, 84, 6)
ORANGE_LIGHT = (255, 240, 226)
GREY = (108, 120, 140)
BORDER = (222, 228, 238)
LIGHT_GREY = (233, 237, 244)
LIGHT_BLUE = (229, 239, 253)
BLUE = (52, 120, 214)
GREEN = (30, 156, 96)
GREEN_LIGHT = (224, 245, 233)
RED = (214, 66, 66)
RED_LIGHT = (253, 231, 231)
GOLD = (240, 182, 40)
SILVER = (166, 176, 192)
BRONZE = (198, 134, 86)


def make_font(size, bold=False):
    """Use a clean system font when available, otherwise Pygame's default."""
    try:
        return pygame.font.SysFont(
            "segoeui,helveticaneue,helvetica,arial,calibri,dejavusans,freesans",
            size, bold=bold
        )
    except Exception:
        return pygame.font.Font(None, size)


F = {
    "title": make_font(56, True),
    "h1": make_font(34, True),
    "h2": make_font(26, True),
    "body": make_font(24),
    "body_b": make_font(24, True),
    "small": make_font(19),
    "small_b": make_font(19, True),
    "tiny": make_font(15, True),
    "xs": make_font(17),
    "score": make_font(40, True),
}

SCENARIO_FONTS = [make_font(s) for s in (26, 24, 22, 20, 18, 16)]
EXPLAIN_FONTS = [make_font(s) for s in (24, 22, 20, 18, 16, 15)]

clock = pygame.time.Clock()

# ==================================================
# GAME SETTINGS
# ==================================================

QUESTION_TIME = 20
TOTAL_QUESTIONS = 6

current_screen = "menu"
game_mode = "Individual"

difficulty = "Easy"
participant_count = 2

participants = []
names = ["Player 1", "Player 2", "Player 3", "Player 4"]
participant_types = ["Individual", "Individual", "Individual", "Individual"]

active_input = None

questions = []
question_index = 0
selected_answer = None
feedback = ""
question_start_time = 0

question_source = "Offline backup"

# Extra state used only by the new interface
feedback_kind = ""          # "", "correct", "wrong" or "timeout"
question_end_time = None    # moment the question was answered / timed out
case_results = []           # one entry per finished case, for the progress bar
gemini_job = None           # background Gemini request (keeps the window responsive)
loading_started = 0
input_fresh = False         # True while a default name is "selected" for replacing

LEVELS = ["Easy", "Medium", "Hard"]
LOADING_MIN_MS = 450

# ==================================================
# BACKUP QUESTIONS
# ==================================================

BACKUP_QUESTIONS = {
    "Easy": [
        {
            "title": "THE SPAM DETECTOR",
            "scenario": "An email system learns from emails already labelled as Spam or Not Spam.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 0,
            "type": "Supervised Learning",
            "explanation": "The system learns from labelled examples."
        },
        {
            "title": "THE CUSTOMER GROUPS",
            "scenario": "A shop discovers groups of similar customers without predefined labels.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 1,
            "type": "Unsupervised Learning",
            "explanation": "It discovers hidden patterns in unlabelled data."
        },
        {
            "title": "THE MAZE ROBOT",
            "scenario": "A robot learns to reach a goal by receiving rewards for good moves.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 2,
            "type": "Reinforcement Learning",
            "explanation": "The robot learns through rewards and penalties."
        },
        {
            "title": "THE HOUSE PRICE PREDICTOR",
            "scenario": "A model studies houses with known prices to predict the price of a new house.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 0,
            "type": "Supervised Learning",
            "explanation": "It learns using examples with known prices."
        },
        {
            "title": "THE MUSIC GROUPING SYSTEM",
            "scenario": "An app groups songs based on similar audio patterns without supplied categories.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 1,
            "type": "Unsupervised Learning",
            "explanation": "It finds similarities without predefined labels."
        },
        {
            "title": "THE GAME-PLAYING AGENT",
            "scenario": "A computer agent improves its game strategy by earning points for successful moves.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 2,
            "type": "Reinforcement Learning",
            "explanation": "It improves its actions using feedback and rewards."
        }
    ],

    "Medium": [
        {
            "title": "MEDICAL DIAGNOSIS",
            "scenario": "A model is trained using medical images labelled as normal or abnormal.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 0,
            "type": "Supervised Learning",
            "explanation": "The training images have known labels."
        },
        {
            "title": "NETWORK ANOMALIES",
            "scenario": "A system studies network traffic and discovers unusual patterns without labelled attacks.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 1,
            "type": "Unsupervised Learning",
            "explanation": "It discovers patterns without labelled examples."
        },
        {
            "title": "THE DELIVERY ROBOT",
            "scenario": "A robot tests different routes and receives rewards for faster successful deliveries.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 2,
            "type": "Reinforcement Learning",
            "explanation": "It learns a policy through rewards from its actions."
        },
        {
            "title": "VOICE RECOGNITION",
            "scenario": "A speech model learns from audio recordings paired with their correct transcripts.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 0,
            "type": "Supervised Learning",
            "explanation": "The audio examples are paired with correct transcripts."
        },
        {
            "title": "SHOPPING BEHAVIOUR",
            "scenario": "A retailer uses clustering to discover customers with similar purchasing behaviour.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 1,
            "type": "Unsupervised Learning",
            "explanation": "Clustering discovers groups in data without supplied group labels."
        },
        {
            "title": "TRAFFIC SIGNAL CONTROL",
            "scenario": "A traffic signal controller learns when to change lights using rewards based on traffic flow.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 2,
            "type": "Reinforcement Learning",
            "explanation": "It learns actions based on rewards from the environment."
        }
    ],

    "Hard": [
        {
            "title": "FRAUD CLASSIFICATION",
            "scenario": "A bank trains a model using historical transactions marked as fraudulent or genuine.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 0,
            "type": "Supervised Learning",
            "explanation": "The historical transactions have known target labels."
        },
        {
            "title": "DIMENSION REDUCTION",
            "scenario": "An analyst uses PCA to find major patterns in data without target labels.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 1,
            "type": "Unsupervised Learning",
            "explanation": "PCA is commonly used as an unsupervised dimensionality reduction technique."
        },
        {
            "title": "AUTONOMOUS NAVIGATION",
            "scenario": "An autonomous agent learns navigation actions through repeated interaction and reward feedback.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 2,
            "type": "Reinforcement Learning",
            "explanation": "The agent improves its policy through interaction with an environment."
        },
        {
            "title": "DISEASE PREDICTION",
            "scenario": "A model uses patient records with confirmed disease outcomes to predict future cases.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 0,
            "type": "Supervised Learning",
            "explanation": "The confirmed outcomes act as training labels."
        },
        {
            "title": "DOCUMENT DISCOVERY",
            "scenario": "An application groups thousands of documents by similarity without predefined topics.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 1,
            "type": "Unsupervised Learning",
            "explanation": "It discovers groups based on similarities in the data."
        },
        {
            "title": "ROBOT ARM CONTROL",
            "scenario": "A robotic arm improves its movements by receiving positive rewards for successful object placement.",
            "options": [
                "Supervised Learning",
                "Unsupervised Learning",
                "Reinforcement Learning"
            ],
            "answer": 2,
            "type": "Reinforcement Learning",
            "explanation": "It learns actions from reward feedback."
        }
    ]
}

# ==================================================
# GEMINI QUESTION GENERATION
# ==================================================

def validate_gemini_questions(generated):
    """Reject malformed or unbalanced AI output before it reaches the game."""
    if not isinstance(generated, list) or len(generated) != 6:
        return None

    valid_types = [
        "Supervised Learning",
        "Unsupervised Learning",
        "Reinforcement Learning"
    ]
    counts = {kind: 0 for kind in valid_types}

    for question in generated:
        if not isinstance(question, dict):
            return None
        required = ("title", "scenario", "options", "answer", "type", "explanation")
        if not all(key in question for key in required):
            return None
        if not all(isinstance(question[key], str) and question[key].strip()
                   for key in ("title", "scenario", "type", "explanation")):
            return None
        if question["type"] not in valid_types:
            return None
        if not isinstance(question["options"], list) or len(question["options"]) != 3:
            return None
        if question["options"] != valid_types:
            return None
        answer = question["answer"]
        if type(answer) is not int or answer not in (0, 1, 2):
            return None
        if question["options"][answer] != question["type"]:
            return None
        counts[question["type"]] += 1

    if any(counts[kind] != 2 for kind in valid_types):
        return None

    random.shuffle(generated)
    return generated


async def generate_gemini_questions(level):
    """Request questions from the same-origin Vercel API; the key stays server-side."""
    if level not in LEVELS:
        return None

    try:
        # Pygbag runs on WebAssembly; aiohttp performs the browser-compatible request.
        import aiohttp
        if sys.platform == "emscripten":
            import js
            api_url = str(js.window.location.origin) + "/api/generate"
        else:
            api_url = os.environ.get(
                "ML_DETECTIVE_API_URL", "http://127.0.0.1:3000/api/generate"
            )

        timeout = aiohttp.ClientTimeout(total=40)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                api_url,
                json={"level": level},
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status != 200:
                    print("Gemini API returned status:", response.status)
                    return None
                data = await response.json()

        return validate_gemini_questions(data.get("questions"))
    except Exception as error:
        print("Gemini generation failed:", error)
        return None


# ==================================================
# UI STATE (mouse, click areas, screen transition)
# ==================================================

mouse_pos = (0, 0)
mouse_down = False
hotspots = []              # (rect, callback) rebuilt every frame by the draw code
transition_start = 0
FADE_MS = 220
running = True
_cursor_is_hand = False


# ==================================================
# GAME LOGIC (no drawing code)
# ==================================================

def total_participants():
    """Number of participants for the current mode, always within 1-4."""
    if game_mode == "Individual":
        return 1
    return max(2, min(4, participant_count))


def go(screen_name):
    """Switch screen. Old click areas are dropped so stale clicks do nothing."""
    global current_screen, transition_start, active_input
    current_screen = screen_name
    hotspots.clear()
    transition_start = pygame.time.get_ticks()
    if screen_name != "setup":
        active_input = None
    try:
        if screen_name == "setup":
            pygame.key.set_repeat(400, 35)      # hold Backspace to delete
        else:
            pygame.key.set_repeat()
    except Exception:
        pass


def focus_field(index):
    global active_input, input_fresh
    if 0 <= index < total_participants():
        active_input = index
        input_fresh = names[index] == f"Player {index + 1}"


def set_participant_count(count):
    global participant_count, active_input
    participant_count = max(2, min(4, count))
    if active_input is not None and active_input >= participant_count:
        active_input = None


def set_participant_type(index, kind):
    if 0 <= index < len(participant_types):
        participant_types[index] = kind


def set_difficulty(level):
    global difficulty
    if level in LEVELS:
        difficulty = level


def open_individual():
    global game_mode, participant_count
    game_mode = "Individual"
    participant_count = 1
    go("setup")
    focus_field(0)


def open_multiplayer():
    global game_mode, participant_count, active_input
    game_mode = "Multiplayer"
    participant_count = 2
    active_input = None
    go("setup")


def go_menu():
    go("menu")


def start_match():
    """Create participants, then request questions in the background."""
    global participants, questions, question_index, selected_answer
    global feedback, feedback_kind, question_end_time, case_results
    global gemini_job, loading_started

    participants = []

    total = total_participants()

    for i in range(total):

        name = names[i].strip()

        if not name:
            name = f"Player {i + 1}"

        participants.append({
            "name": name,
            "type": participant_types[i],
            "score": 0,
            "correct": 0,
            "turns": 0
        })

    questions = []
    question_index = 0
    selected_answer = None
    feedback = ""
    feedback_kind = ""
    question_end_time = None
    case_results = []

    job = {"done": False, "result": None, "level": difficulty}

    async def worker():
        try:
            job["result"] = await generate_gemini_questions(job["level"])
        except Exception as error:
            print("Gemini generation failed:", error)
            job["result"] = None
        finally:
            job["done"] = True

    gemini_job = job
    loading_started = pygame.time.get_ticks()
    asyncio.create_task(worker())
    go("loading")


def finish_loading():
    """Same fallback logic as before: Gemini questions, else offline backup."""
    global questions, question_source, question_start_time

    generated = gemini_job["result"]
    level = gemini_job["level"]

    if generated:
        questions = generated
        question_source = "Gemini AI"
    else:
        questions = BACKUP_QUESTIONS[level].copy()
        random.shuffle(questions)
        question_source = "Offline backup"

    question_start_time = pygame.time.get_ticks()
    go("game")


def next_question():

    global question_index, selected_answer, feedback, feedback_kind
    global question_start_time, question_end_time

    if not feedback:
        return

    question_index += 1

    if question_index >= len(questions):
        go("result")
    else:
        selected_answer = None
        feedback = ""
        feedback_kind = ""
        question_end_time = None
        question_start_time = pygame.time.get_ticks()


def submit_answer(answer):

    global selected_answer, feedback, feedback_kind, question_end_time

    if feedback or not questions:
        return

    if answer not in (0, 1, 2):
        return

    selected_answer = answer
    question_end_time = pygame.time.get_ticks()

    current_player = question_index % len(participants)
    question = questions[question_index]

    participants[current_player]["turns"] += 1

    if answer == question["answer"]:
        participants[current_player]["score"] += 10
        participants[current_player]["correct"] += 1
        feedback = "Correct! +10 points"
        feedback_kind = "correct"
    else:
        feedback = "Incorrect! " + question["explanation"]
        feedback_kind = "wrong"

    case_results.append(feedback_kind)


def handle_timeout(now):
    global feedback, feedback_kind, question_end_time

    feedback = "Time's up! No points awarded."
    feedback_kind = "timeout"
    question_end_time = now

    current_player = question_index % len(participants)
    participants[current_player]["turns"] += 1
    case_results.append("timeout")


def question_remaining(now):
    """Seconds left for the current question (float, never below 0)."""
    reference = question_end_time if question_end_time is not None else now
    elapsed = (reference - question_start_time) / 1000
    return max(0.0, QUESTION_TIME - elapsed)


def update_game_state(now):
    if current_screen == "loading":
        if (gemini_job is not None and gemini_job["done"]
                and now - loading_started >= LOADING_MIN_MS):
            finish_loading()

    elif current_screen == "game" and questions and not feedback:
        if question_remaining(now) <= 0:
            handle_timeout(now)


# ==================================================
# UI TOOLKIT
# ==================================================

_text_cache = {}
_shadow_cache = {}
_emblem_cache = {}


def lerp_colour(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def render(text, font, colour):
    key = (text, id(font), colour)
    surface = _text_cache.get(key)
    if surface is None:
        if len(_text_cache) > 900:
            _text_cache.clear()
        surface = font.render(text, True, colour)
        _text_cache[key] = surface
    return surface


def draw_text(text, font, colour, x, y, anchor="center"):
    surface = render(str(text), font, colour)
    rect = surface.get_rect()
    setattr(rect, anchor, (int(x), int(y)))
    screen.blit(surface, rect)
    return rect


def ellipsize(text, font, max_width):
    text = str(text)
    if font.size(text)[0] <= max_width:
        return text
    while text and font.size(text + "...")[0] > max_width:
        text = text[:-1]
    return text.rstrip() + "..."


def wrap_lines(text, font, max_width):
    lines = []
    current = ""
    for word in str(text).split():
        trial = (current + " " + word).strip()
        if font.size(trial)[0] <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def layout_wrapped(text, fonts, width, max_height, line_gap=4):
    """Pick the largest font whose wrapped text fits max_height. Returns (font, lines, height)."""
    for font in fonts:
        lines = wrap_lines(text, font, width)
        height = len(lines) * (font.get_linesize() + line_gap) - line_gap
        if height <= max_height:
            return font, lines, height

    font = fonts[-1]
    lines = wrap_lines(text, font, width)
    max_lines = max(1, (max_height + line_gap) // (font.get_linesize() + line_gap))
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = ellipsize(lines[-1].rstrip(".") + "...", font, width)
    height = len(lines) * (font.get_linesize() + line_gap) - line_gap
    return font, lines, height


def draw_lines(font, lines, colour, x, y, width, line_gap=4, centered=False):
    for line in lines:
        if centered:
            draw_text(line, font, colour, x + width // 2, y, "midtop")
        else:
            draw_text(line, font, colour, x, y, "topleft")
        y += font.get_linesize() + line_gap


def draw_wrapped_fit(text, fonts, colour, rect, line_gap=4, centered=False):
    """Wrap text inside rect, using the largest font that fits (never overflows)."""
    font, lines, _ = layout_wrapped(text, fonts, rect.w, rect.h, line_gap)
    draw_lines(font, lines, colour, rect.x, rect.y, rect.w, line_gap, centered)


def fit_font(text, fonts, max_width):
    """First font in the list whose rendering of text fits max_width."""
    for font in fonts:
        if font.size(text)[0] <= max_width:
            return font
    return fonts[-1]


def add_hotspot(rect, callback):
    hotspots.append((pygame.Rect(rect), callback))


def hovered(rect):
    return rect.collidepoint(mouse_pos)


def draw_shadow(rect, radius=18, blur=14, alpha=40, dy=6):
    key = (rect.w, rect.h, radius, blur, alpha)
    shadow = _shadow_cache.get(key)
    if shadow is None:
        shadow = pygame.Surface((rect.w + 2 * blur, rect.h + 2 * blur), pygame.SRCALPHA)
        for i in range(blur, 0, -1):
            a = int(alpha * (1 - i / blur) ** 2)
            inflated = pygame.Rect(blur - i, blur - i, rect.w + 2 * i, rect.h + 2 * i)
            pygame.draw.rect(shadow, (24, 40, 84, a), inflated, border_radius=radius + i)
        _shadow_cache[key] = shadow
    screen.blit(shadow, (rect.x - blur, rect.y - blur + dy))


def draw_card(rect, fill=WHITE, border=BORDER, radius=18, shadow=True,
              border_width=1, blur=14, alpha=40, dy=6):
    rect = pygame.Rect(rect)
    if shadow:
        draw_shadow(rect, radius, blur, alpha, dy)
    pygame.draw.rect(screen, fill, rect, border_radius=radius)
    if border and border_width:
        pygame.draw.rect(screen, border, rect, border_width, border_radius=radius)
    return rect


def draw_pill(text, font, fg, bg, x, y, anchor="midleft", pad=14, height=30):
    surface = render(text, font, fg)
    rect = pygame.Rect(0, 0, surface.get_width() + pad * 2, height)
    setattr(rect, anchor, (int(x), int(y)))
    pygame.draw.rect(screen, bg, rect, border_radius=height // 2)
    screen.blit(surface, surface.get_rect(center=rect.center))
    return rect


def draw_button(rect, label, style="primary", callback=None, font=None,
                icon=None, force_hover=None):
    """Primary (orange) or secondary (outlined navy) button with hover/pressed states."""
    rect = pygame.Rect(rect)
    font = font or F["h2"]
    inside = hovered(rect)
    hover = inside if force_hover is None else force_hover
    down = hover and mouse_down

    shown = rect.move(0, 1 if down else 0)

    if style == "primary":
        fill = ORANGE_PRESS if down else (ORANGE_DARK if hover else ORANGE)
        text_colour = WHITE
        border = None
    else:
        fill = LIGHT_BLUE if hover else WHITE
        text_colour = NAVY
        border = NAVY

    draw_shadow(shown, 14, 10, 52 if hover else 34, 4)
    pygame.draw.rect(screen, fill, shown, border_radius=14)
    if border:
        pygame.draw.rect(screen, border, shown, 2, border_radius=14)

    icon_size = 22
    room = rect.w - 28 - (icon_size + 10 if icon else 0)
    font = fit_font(label, [font, F["small_b"], F["xs"]], room)
    label_surface = render(label, font, text_colour)
    gap = 10 if icon else 0
    total = label_surface.get_width() + (icon_size + gap if icon else 0)
    x = shown.centerx - total // 2
    if icon:
        icon(screen, x + icon_size // 2, shown.centery, icon_size, text_colour)
        x += icon_size + gap
    screen.blit(label_surface, label_surface.get_rect(midleft=(x, shown.centery)))

    if callback:
        add_hotspot(rect, callback)
    return hover


def draw_segmented(rect, options, selected, callbacks, font=None):
    """Segmented control: the selected segment is solid orange."""
    rect = pygame.Rect(rect)
    font = font or F["small_b"]
    pygame.draw.rect(screen, LIGHT_GREY, rect, border_radius=rect.h // 2)
    segment_w = rect.w / len(options)
    for i, label in enumerate(options):
        seg = pygame.Rect(int(rect.x + i * segment_w) + 3, rect.y + 3,
                          int(segment_w) - 6, rect.h - 6)
        is_selected = (i == selected)
        if is_selected:
            pygame.draw.rect(screen, ORANGE, seg, border_radius=seg.h // 2)
            colour = WHITE
        else:
            if hovered(seg):
                pygame.draw.rect(screen, WHITE, seg, border_radius=seg.h // 2)
            colour = NAVY
        draw_text(label, font, colour, seg.centerx, seg.centery)
        add_hotspot(seg, callbacks[i])


def draw_inline_items(items, y, font, colour, centre_x=WIDTH // 2, gap=22):
    """Row of short texts separated by small dots (avoids special glyphs)."""
    surfaces = [render(t, font, colour) for t in items]
    total = sum(s.get_width() for s in surfaces) + gap * (len(items) - 1) + 0
    x = centre_x - total // 2
    for i, surface in enumerate(surfaces):
        screen.blit(surface, surface.get_rect(midleft=(x, y)))
        x += surface.get_width()
        if i < len(surfaces) - 1:
            pygame.draw.circle(screen, ORANGE, (x + gap // 2, y), 3)
            x += gap


# ---------- icons (drawn with shapes, so no font/emoji dependency) ----------

def icon_user(surf, cx, cy, s, colour):
    pygame.draw.circle(surf, colour, (int(cx), int(cy - s * 0.2)), max(2, int(s * 0.2)))
    body = pygame.Rect(0, 0, int(s * 0.66), int(s * 0.34))
    body.midtop = (int(cx), int(cy + s * 0.06))
    radius = int(s * 0.3)
    pygame.draw.rect(surf, colour, body, border_top_left_radius=radius,
                     border_top_right_radius=radius)


def icon_group(surf, cx, cy, s, colour, side=None):
    side = side or lerp_colour(colour, WHITE, 0.45)
    icon_user(surf, cx - s * 0.36, cy + s * 0.06, s * 0.72, side)
    icon_user(surf, cx + s * 0.36, cy + s * 0.06, s * 0.72, side)
    icon_user(surf, cx, cy, s, colour)


def icon_magnifier(surf, cx, cy, s, colour, fill=None):
    lens = (int(cx - s * 0.1), int(cy - s * 0.1))
    radius = max(3, int(s * 0.3))
    pygame.draw.line(surf, colour, (int(cx + s * 0.12), int(cy + s * 0.12)),
                     (int(cx + s * 0.38), int(cy + s * 0.38)), max(3, int(s * 0.15)))
    pygame.draw.circle(surf, colour, (int(cx + s * 0.38), int(cy + s * 0.38)),
                       max(2, int(s * 0.075)))
    if fill:
        pygame.draw.circle(surf, fill, lens, radius)
    pygame.draw.circle(surf, colour, lens, radius, max(2, int(s * 0.1)))


def icon_check(surf, cx, cy, s, colour):
    points = [(cx - s * 0.24, cy + s * 0.0), (cx - s * 0.06, cy + s * 0.18),
              (cx + s * 0.26, cy - s * 0.18)]
    pygame.draw.lines(surf, colour, False, [(int(x), int(y)) for x, y in points],
                      max(3, int(s * 0.14)))


def icon_cross(surf, cx, cy, s, colour):
    d = s * 0.2
    w = max(3, int(s * 0.14))
    pygame.draw.line(surf, colour, (int(cx - d), int(cy - d)), (int(cx + d), int(cy + d)), w)
    pygame.draw.line(surf, colour, (int(cx - d), int(cy + d)), (int(cx + d), int(cy - d)), w)


def icon_crown(surf, cx, cy, s, colour):
    pts = [(-0.42, 0.28), (-0.42, -0.2), (-0.2, 0.04), (0, -0.32),
           (0.2, 0.04), (0.42, -0.2), (0.42, 0.28)]
    pygame.draw.polygon(surf, colour, [(int(cx + x * s), int(cy + y * s)) for x, y in pts])
    for x, y in ((-0.42, -0.2), (0, -0.32), (0.42, -0.2)):
        pygame.draw.circle(surf, colour, (int(cx + x * s), int(cy + y * s)), max(2, int(s * 0.07)))


def icon_arrow_right(surf, cx, cy, s, colour):
    w = max(3, int(s * 0.13))
    pygame.draw.line(surf, colour, (int(cx - s * 0.3), int(cy)), (int(cx + s * 0.28), int(cy)), w)
    pygame.draw.lines(surf, colour, False,
                      [(int(cx + s * 0.06), int(cy - s * 0.24)), (int(cx + s * 0.3), int(cy)),
                       (int(cx + s * 0.06), int(cy + s * 0.24))], w)


def icon_chevron_left(surf, cx, cy, s, colour):
    pygame.draw.lines(surf, colour, False,
                      [(int(cx + s * 0.16), int(cy - s * 0.26)), (int(cx - s * 0.14), int(cy)),
                       (int(cx + s * 0.16), int(cy + s * 0.26))], max(3, int(s * 0.14)))


def icon_bars(surf, cx, cy, s, colour, level):
    heights = (0.38, 0.62, 0.86)
    width = s * 0.2
    for i, h in enumerate(heights):
        bar = pygame.Rect(0, 0, int(width), int(s * h))
        bar.midbottom = (int(cx + (i - 1) * s * 0.3), int(cy + s * 0.43))
        shade = colour if i <= level else lerp_colour(colour, WHITE, 0.65)
        pygame.draw.rect(surf, shade, bar, border_radius=3)


def get_emblem(size):
    """Detective magnifier with a tiny neural-network inside the lens (anti-aliased)."""
    emblem = _emblem_cache.get(size)
    if emblem is not None:
        return emblem

    big = size * 4
    surf = pygame.Surface((big, big), pygame.SRCALPHA)
    c = big // 2
    pygame.draw.circle(surf, ORANGE, (c, c), int(big * 0.49))

    lens = (int(c - big * 0.07), int(c - big * 0.07))
    lens_r = int(big * 0.26)

    pygame.draw.line(surf, WHITE, (int(c + big * 0.13), int(c + big * 0.13)),
                     (int(c + big * 0.34), int(c + big * 0.34)), int(big * 0.085))
    pygame.draw.circle(surf, WHITE, (int(c + big * 0.34), int(c + big * 0.34)), int(big * 0.042))
    pygame.draw.circle(surf, WHITE, lens, lens_r + int(big * 0.04))
    pygame.draw.circle(surf, NAVY, lens, lens_r)

    nodes = [(-0.12, -0.10), (0.10, -0.14), (0.14, 0.08), (-0.04, 0.14), (-0.16, 0.06)]
    pts = [(int(lens[0] + x * big * 0.9), int(lens[1] + y * big * 0.9)) for x, y in nodes]
    links = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0), (0, 2), (1, 3)]
    for a, b in links:
        pygame.draw.line(surf, (120, 150, 215), pts[a], pts[b], max(2, int(big * 0.012)))
    for i, p in enumerate(pts):
        pygame.draw.circle(surf, ORANGE if i % 2 == 0 else WHITE, p, int(big * 0.028))

    emblem = pygame.transform.smoothscale(surf, (size, size))
    _emblem_cache[size] = emblem
    return emblem


def draw_brand(x, y):
    emblem = get_emblem(44)
    screen.blit(emblem, emblem.get_rect(midleft=(x, y)))
    first = draw_text("ML DETECTIVE ", F["h2"], NAVY, x + 54, y, "midleft")
    draw_text("ARENA", F["h2"], ORANGE, first.right, y, "midleft")


def draw_background():
    screen.fill(BG)
    pygame.draw.rect(screen, ORANGE, (0, 0, WIDTH, 6))


def draw_timer_ring(cx, cy, radius, fraction, seconds_text, colour):
    thickness = 8
    pygame.draw.circle(screen, LIGHT_GREY, (cx, cy), radius, thickness)
    if fraction > 0:
        start = -math.pi / 2
        end = start + 2 * math.pi * min(1.0, fraction)
        steps = max(3, int(70 * min(1.0, fraction)))
        outer, inner = [], []
        for i in range(steps + 1):
            a = start + (end - start) * i / steps
            outer.append((cx + math.cos(a) * radius, cy + math.sin(a) * radius))
            inner.append((cx + math.cos(a) * (radius - thickness),
                          cy + math.sin(a) * (radius - thickness)))
        pygame.draw.polygon(screen, colour, outer + inner[::-1])
    draw_text(seconds_text, F["h1"], colour, cx, cy)


DIFFICULTY_STYLE = {
    "Easy": (GREEN, GREEN_LIGHT),
    "Medium": (ORANGE_DARK, ORANGE_LIGHT),
    "Hard": (RED, RED_LIGHT),
}

TYPE_INFO = [
    ("Supervised Learning", BLUE, "Learns from labelled examples"),
    ("Unsupervised Learning", GREEN, "Finds patterns in unlabelled data"),
    ("Reinforcement Learning", ORANGE, "Learns from rewards and penalties"),
]


# ==================================================
# SCREEN: MAIN MENU
# ==================================================

def draw_menu():
    draw_background()

    emblem = get_emblem(120)
    screen.blit(emblem, emblem.get_rect(center=(WIDTH // 2, 96)))

    first = render("ML DETECTIVE ", F["title"], NAVY)
    second = render("ARENA", F["title"], ORANGE)
    x = WIDTH // 2 - (first.get_width() + second.get_width()) // 2
    screen.blit(first, first.get_rect(midleft=(x, 184)))
    screen.blit(second, second.get_rect(midleft=(x + first.get_width(), 184)))
    draw_text("Crack the case. Identify the learning.", F["body"], GREY, WIDTH // 2, 228)

    cards = [
        (pygame.Rect(105, 258, 400, 226), "Individual Mode", "One detective, solo practice",
         "Work through six cases on your own and aim for the highest score.",
         icon_user, ORANGE_LIGHT, open_individual),
        (pygame.Rect(545, 258, 400, 226), "Multiplayer Mode", "2-4 participants, one computer",
         "Take turns on the same computer. The highest score wins.",
         icon_group, LIGHT_BLUE, open_multiplayer),
    ]

    for rect, title, subtitle, description, icon, circle_colour, callback in cards:
        hot = hovered(rect)
        shown = rect.move(0, -4 if hot else 0)
        draw_card(shown, border=ORANGE if hot else BORDER, border_width=2 if hot else 1,
                  blur=18, alpha=58 if hot else 40, radius=22)
        pygame.draw.circle(screen, circle_colour, (shown.x + 62, shown.y + 58), 36)
        icon(screen, shown.x + 62, shown.y + 58, 46, NAVY)
        draw_text(title, F["h2"], NAVY, shown.x + 114, shown.y + 44, "midleft")
        draw_text(subtitle, F["small"], GREY, shown.x + 114, shown.y + 74, "midleft")
        draw_wrapped_fit(description, [F["small"]], NAVY,
                         pygame.Rect(shown.x + 28, shown.y + 104, shown.w - 56, 56))
        button = pygame.Rect(shown.x + 28, shown.bottom - 62, shown.w - 56, 44)
        draw_button(button, "PLAY", "primary", None, F["h2"], icon_arrow_right, force_hover=hot)
        add_hotspot(rect, callback)

    draw_text("THE THREE TYPES OF LEARNING", F["tiny"], GREY, WIDTH // 2, 512)
    for i, (title, colour, definition) in enumerate(TYPE_INFO):
        rect = pygame.Rect(55 + i * 320, 530, 300, 100)
        draw_card(rect, radius=16, blur=10, alpha=28, dy=4)
        pygame.draw.rect(screen, colour, (rect.x, rect.y + 16, 6, rect.h - 32), border_radius=3)
        draw_text(title, F["small_b"], NAVY, rect.x + 24, rect.y + 28, "midleft")
        draw_wrapped_fit(definition, [F["small"], F["xs"]], GREY,
                         pygame.Rect(rect.x + 24, rect.y + 46, rect.w - 44, 48), line_gap=2)

    draw_inline_items(["6 cases per match", "20 seconds per case",
                       "10 points per correct answer"], 676, F["small"], GREY)


# ==================================================
# SCREEN: PARTICIPANT SETUP
# ==================================================

def draw_name_field(index, rect):
    active = (active_input == index)
    pygame.draw.rect(screen, WHITE, rect, border_radius=12)
    pygame.draw.rect(screen, ORANGE if active else BORDER, rect, 2, border_radius=12)

    text = names[index]
    max_width = rect.w - 28
    font = F["body"]
    while text and font.size(text)[0] > max_width:      # keep the end of long names visible
        text = text[1:]

    if text:
        text_rect = draw_text(text, font, NAVY, rect.x + 14, rect.centery, "midleft")
        if active and input_fresh:
            pygame.draw.rect(screen, LIGHT_BLUE, text_rect.inflate(6, 6), border_radius=5)
            draw_text(text, font, NAVY, rect.x + 14, rect.centery, "midleft")
    else:
        text_rect = pygame.Rect(rect.x + 14, rect.centery, 0, 0)
        draw_text(f"Player {index + 1}", font, BORDER, rect.x + 14, rect.centery, "midleft")

    if active and (pygame.time.get_ticks() // 500) % 2 == 0:
        x = text_rect.right + 2 if text else rect.x + 14
        pygame.draw.line(screen, ORANGE, (x, rect.y + 11), (x, rect.bottom - 11), 2)

    add_hotspot(rect, lambda i=index: focus_field(i))


def draw_setup():
    draw_background()
    multi = game_mode == "Multiplayer"
    total = total_participants()

    draw_button(pygame.Rect(30, 24, 112, 44), "Back", "secondary", go_menu,
                F["small_b"], icon_chevron_left)
    draw_text("GAME SETUP", F["h1"], NAVY, WIDTH // 2, 40)
    draw_pill(f"{game_mode} mode", F["small_b"], NAVY, LIGHT_BLUE, WIDTH // 2, 80,
              "center", height=28)

    # ---- participants card ----
    top = 112
    rows_top = top + (186 if multi else 88)
    card_h = (rows_top - top) + total * 72 + 18
    card = draw_card(pygame.Rect(40, top, 620, card_h))
    icon = icon_group if multi else icon_user
    icon(screen, card.x + 40, top + 38, 26, NAVY)
    draw_text("Participants", F["h2"], NAVY, card.x + 70, top + 38, "midleft")

    if multi:
        draw_text("How many participants?", F["small"], GREY, card.x + 24, top + 86, "midleft")
        draw_segmented(pygame.Rect(card.x + 24, top + 104, 240, 46), ["2", "3", "4"],
                       participant_count - 2,
                       [lambda n=n: set_participant_count(n) for n in (2, 3, 4)],
                       F["body_b"])

    draw_text("Name" if not multi else "Name and type", F["tiny"], GREY,
              card.x + 76, rows_top - 12, "midleft")

    for i in range(total):
        y = rows_top + i * 72
        pygame.draw.circle(screen, NAVY, (card.x + 44, y + 30), 19)
        draw_text(str(i + 1), F["body_b"], WHITE, card.x + 44, y + 30)
        field = pygame.Rect(card.x + 76, y + 6, 292, 48)
        draw_name_field(i, field)
        kind = participant_types[i]
        draw_segmented(pygame.Rect(field.right + 14, y + 6, 212, 48),
                       ["Individual", "Team"], 0 if kind == "Individual" else 1,
                       [lambda i=i: set_participant_type(i, "Individual"),
                        lambda i=i: set_participant_type(i, "Team")])

    # ---- match info strip ----
    info = draw_card(pygame.Rect(40, card.bottom + 16, 620, 74), radius=16, blur=10, alpha=28, dy=4)
    draw_inline_items(["6 cases per match", "20 seconds per case",
                       "10 points per correct answer"], info.y + 24, F["small"], NAVY,
                      centre_x=info.centerx, gap=18)
    note = ("Participants answer in turn, one case each, in the order shown."
            if multi else "The participant answers all six cases.")
    draw_text(note, F["small"], GREY, info.centerx, info.y + 52)

    # ---- how to play (only when there is room) ----
    howto_top = info.bottom + 16
    if howto_top + 132 <= HEIGHT - 20:  # fits for 1-2 participants
        howto = draw_card(pygame.Rect(40, howto_top, 620, 132), radius=16, blur=10, alpha=28, dy=4)
        draw_text("HOW TO PLAY", F["tiny"], GREY, howto.x + 24, howto.y + 24, "midleft")
        steps = ["Read the case file carefully.",
                 "Choose Supervised, Unsupervised or Reinforcement Learning.",
                 "Answer before the 20-second timer runs out."]
        for i, step in enumerate(steps):
            y = howto.y + 54 + i * 28
            pygame.draw.circle(screen, ORANGE_LIGHT, (howto.x + 36, y), 11)
            draw_text(str(i + 1), F["small_b"], ORANGE_DARK, howto.x + 36, y)
            draw_text(step, F["small"], NAVY, howto.x + 58, y, "midleft")

    # ---- difficulty ----
    right = draw_card(pygame.Rect(690, top, 320, 352))
    draw_text("Difficulty", F["h2"], NAVY, right.x + 24, top + 34, "midleft")
    details = [("Easy", "Beginner-friendly cases", GREEN),
               ("Medium", "Real-world applications", ORANGE_DARK),
               ("Hard", "Technical, detailed cases", RED)]
    for i, (level, description, colour) in enumerate(details):
        box = pygame.Rect(right.x + 16, top + 62 + i * 94, right.w - 32, 82)
        selected = difficulty == level
        hot = hovered(box)
        fill = ORANGE_LIGHT if selected else (LIGHT_GREY if hot else WHITE)
        pygame.draw.rect(screen, fill, box, border_radius=14)
        pygame.draw.rect(screen, ORANGE if selected else BORDER, box,
                         3 if selected else 1, border_radius=14)
        pygame.draw.circle(screen, WHITE, (box.x + 38, box.centery), 26)
        icon_bars(screen, box.x + 38, box.centery, 34, colour, i)
        draw_text(level, F["h2"], NAVY, box.x + 78, box.y + 30, "midleft")
        draw_wrapped_fit(description, [F["xs"]], GREY,
                         pygame.Rect(box.x + 78, box.y + 46, box.w - 90, 26))
        if selected:
            pygame.draw.circle(screen, ORANGE, (box.right - 26, box.y + 26), 13)
            icon_check(screen, box.right - 26, box.y + 26, 18, WHITE)
        add_hotspot(box, lambda level=level: set_difficulty(level))

    draw_button(pygame.Rect(690, 482, 320, 68), "START MATCH", "primary", start_match,
                F["h2"], icon_arrow_right)
    plural = "participants" if total > 1 else "participant"
    draw_inline_items([f"{total} {plural}", f"{difficulty} level"], 580, F["small"], GREY,
                      centre_x=850)


# ==================================================
# SCREEN: LOADING
# ==================================================

def draw_loading():
    draw_background()
    card = draw_card(pygame.Rect(255, 220, 540, 270), radius=24, blur=18)
    cx, cy = card.centerx, card.y + 92
    phase = (pygame.time.get_ticks() / 90.0) % 12
    for i in range(12):
        angle = i * math.pi / 6 - math.pi / 2
        age = (phase - i) % 12
        colour = lerp_colour(ORANGE, BORDER, min(1.0, age / 9.0))
        radius = 6 if age < 3 else 4
        pygame.draw.circle(screen, colour, (int(cx + math.cos(angle) * 34),
                                            int(cy + math.sin(angle) * 34)), radius)
    draw_text("GENERATING DETECTIVE CASES...", F["h2"], NAVY, card.centerx, card.y + 168)
    draw_text("Please wait a moment", F["body"], GREY, card.centerx, card.y + 204)
    draw_text("Offline backup questions are used if Gemini is unavailable.",
              F["small"], GREY, card.centerx, card.y + 238)


# ==================================================
# SCREEN: GAMEPLAY
# ==================================================

def draw_scoreboard(player_index):
    n = len(participants)
    card = draw_card(pygame.Rect(30, 98, 240, 50 + n * 58 + 8))
    draw_text("SCOREBOARD", F["tiny"], GREY, card.x + 20, card.y + 26, "midleft")
    for i, p in enumerate(participants):
        row = pygame.Rect(card.x + 10, card.y + 46 + i * 58, card.w - 20, 52)
        current = (i == player_index)
        if current:
            pygame.draw.rect(screen, ORANGE_LIGHT, row, border_radius=12)
            pygame.draw.rect(screen, ORANGE, (row.x, row.y + 8, 4, row.h - 16), border_radius=2)
        icon = icon_group if p["type"] == "Team" else icon_user
        icon(screen, row.x + 28, row.centery, 22, ORANGE_DARK if current else GREY)
        draw_text(ellipsize(p["name"], F["small_b"], 112), F["small_b"], NAVY,
                  row.x + 50, row.centery - 8, "midleft")
        draw_text("YOUR TURN" if current else p["type"], F["tiny"],
                  ORANGE_DARK if current else GREY, row.x + 50, row.centery + 11, "midleft")
        draw_text(str(p["score"]), F["h2"], NAVY, row.right - 12, row.centery, "midright")
    return card


def draw_game():
    draw_background()
    question = questions[question_index]
    player_index = question_index % len(participants)
    player = participants[player_index]
    now = pygame.time.get_ticks()
    remaining = question_remaining(now)
    answered = bool(feedback)

    # ---- header ----
    draw_brand(30, 38)
    right_edge = WIDTH - 30
    case_pill = draw_pill(f"CASE {question_index + 1} / {len(questions)}", F["small_b"],
                          NAVY, LIGHT_BLUE, right_edge, 38, "midright", height=32)
    level_fg, level_bg = DIFFICULTY_STYLE.get(difficulty, (NAVY, LIGHT_BLUE))
    draw_pill(difficulty.upper(), F["small_b"], level_fg, level_bg,
              case_pill.left - 10, 38, "midright", height=32)

    # ---- progress segments ----
    main_x, main_w = 290, 730
    count = len(questions)
    seg_w = (main_w - (count - 1) * 8) / count
    colours = {"correct": GREEN, "wrong": RED, "timeout": ORANGE}
    for i in range(count):
        seg = pygame.Rect(int(main_x + i * (seg_w + 8)), 76, int(seg_w), 8)
        if i < len(case_results):
            colour = colours[case_results[i]]
        elif i == question_index:
            colour = NAVY
        else:
            colour = LIGHT_GREY
        pygame.draw.rect(screen, colour, seg, border_radius=4)

    # ---- left column ----
    board = draw_scoreboard(player_index)
    scoring = draw_card(pygame.Rect(30, board.bottom + 14, 240, 118), radius=16, blur=10, alpha=28, dy=4)
    draw_text("SCORING", F["tiny"], GREY, scoring.x + 20, scoring.y + 24, "midleft")
    for i, (dot, text) in enumerate([(GREEN, "Correct: +10 points"),
                                     (RED, "Wrong: 0 points"),
                                     (ORANGE, "Time's up: 0 points")]):
        y = scoring.y + 52 + i * 22
        pygame.draw.circle(screen, dot, (scoring.x + 26, y), 5)
        draw_text(ellipsize(text, F["small"], scoring.w - 56), F["small"], NAVY,
                  scoring.x + 42, y, "midleft")

    source = draw_card(pygame.Rect(30, 638, 240, 54), radius=16, blur=10, alpha=28, dy=4)
    draw_text("QUESTIONS", F["tiny"], GREY, source.x + 20, source.y + 18, "midleft")
    pygame.draw.circle(screen, BLUE if question_source == "Gemini AI" else GREY,
                       (source.x + 26, source.y + 36), 5)
    draw_text(question_source, F["small_b"], NAVY, source.x + 42, source.y + 36, "midleft")

    # ---- turn banner with countdown ----
    banner = draw_card(pygame.Rect(main_x, 98, main_w, 68))
    pygame.draw.circle(screen, NAVY, (banner.x + 46, banner.centery), 24)
    draw_text(player["name"][:1].upper(), F["h2"], WHITE, banner.x + 46, banner.centery)
    draw_text("NOW PLAYING", F["tiny"], ORANGE_DARK, banner.x + 88, banner.y + 19, "midleft")
    name_font = F["h1"]
    name_text = ellipsize(player["name"], name_font, 330)
    name_rect = draw_text(name_text, name_font, NAVY, banner.x + 88, banner.y + 44, "midleft")
    draw_pill(player["type"].upper(), F["tiny"], NAVY, LIGHT_BLUE, name_rect.right + 12,
              name_rect.centery, "midleft", pad=10, height=22)

    ring_colour = GREEN if remaining > 10 else (ORANGE if remaining > 5 else RED)
    seconds = int(math.ceil(remaining))
    draw_text("TIME LEFT", F["tiny"], GREY, banner.right - 94, banner.centery, "midright")
    draw_timer_ring(banner.right - 50, banner.centery, 26, remaining / QUESTION_TIME,
                    str(seconds), ring_colour)

    # ---- question card (height follows the scenario text) ----
    scen_font, scen_lines, scen_h = layout_wrapped(
        question["scenario"], SCENARIO_FONTS, main_w - 56, 112, 5)
    card_h = max(172, min(238, 92 + scen_h + 16))
    qcard = draw_card(pygame.Rect(main_x, 178, main_w, card_h))
    draw_pill("CASE FILE", F["tiny"], ORANGE_DARK, ORANGE_LIGHT, qcard.x + 28 + 18,
              qcard.y + 24, "midleft", pad=12, height=26)
    icon_magnifier(screen, qcard.x + 28 + 4, qcard.y + 24, 18, ORANGE_DARK)
    draw_text(ellipsize(question["title"], F["h2"], main_w - 56), F["h2"], NAVY,
              qcard.x + 28, qcard.y + 58, "midleft")
    pygame.draw.line(screen, BORDER, (qcard.x + 28, qcard.y + 80),
                     (qcard.right - 28, qcard.y + 80), 1)
    draw_lines(scen_font, scen_lines, NAVY, qcard.x + 28, qcard.y + 92, main_w - 56, 5)

    # ---- answer buttons ----
    answers_top = qcard.bottom + 12
    option_rects = []
    for i, option in enumerate(question["options"][:3]):
        rect = pygame.Rect(main_x, answers_top + i * 58, main_w, 50)
        option_rects.append(rect)
        is_correct = (i == question["answer"])
        is_chosen = (i == selected_answer)
        hot = hovered(rect) and not answered

        fill, border, text_colour = WHITE, BORDER, NAVY
        badge_fill, badge_text = ORANGE_LIGHT, ORANGE_DARK
        mark = None
        if answered:
            if is_correct:
                fill, border, badge_fill, mark = GREEN_LIGHT, GREEN, GREEN, "check"
            elif is_chosen:
                fill, border, badge_fill, mark = RED_LIGHT, RED, RED, "cross"
            else:
                text_colour = GREY
                badge_fill, badge_text = LIGHT_GREY, GREY
        elif hot:
            fill, border = ORANGE_LIGHT, ORANGE

        draw_card(rect, fill=fill, border=border, border_width=2 if (hot or (answered and (is_correct or is_chosen))) else 1,
                  radius=16, blur=10, alpha=30 if not hot else 46, dy=4)
        pygame.draw.circle(screen, badge_fill, (rect.x + 36, rect.centery), 18)
        if mark == "check":
            icon_check(screen, rect.x + 36, rect.centery, 22, WHITE)
        elif mark == "cross":
            icon_cross(screen, rect.x + 36, rect.centery, 22, WHITE)
        else:
            draw_text("ABC"[i], F["body_b"], badge_text, rect.x + 36, rect.centery)
        draw_text(option, F["body_b"], text_colour, rect.x + 72, rect.centery, "midleft")
        if answered and is_chosen:
            draw_pill("YOUR ANSWER", F["tiny"], WHITE, RED if not is_correct else GREEN,
                      rect.right - 18, rect.centery, "midright", pad=10, height=24)
        if not answered:
            add_hotspot(rect, lambda i=i: submit_answer(i))

    # ---- feedback / hint panel ----
    panel_top = answers_top + 3 * 58 - 8 + 10
    panel = pygame.Rect(main_x, panel_top, main_w, min(168, HEIGHT - 20 - panel_top))
    if answered:
        accent = {"correct": GREEN, "wrong": RED, "timeout": ORANGE}[feedback_kind]
        tint = {"correct": GREEN_LIGHT, "wrong": RED_LIGHT, "timeout": ORANGE_LIGHT}[feedback_kind]
        draw_card(panel, fill=tint, border=accent, radius=16, blur=10, alpha=28, dy=4)
        pygame.draw.rect(screen, accent, (panel.x, panel.y + 14, 6, panel.h - 28), border_radius=3)
        headline = {"correct": "Correct! +10 points",
                    "wrong": "Incorrect - 0 points",
                    "timeout": "Time's up! No points awarded."}[feedback_kind]
        draw_text(headline, F["h2"], accent, panel.x + 28, panel.y + 32, "midleft")
        last = question_index >= len(questions) - 1
        draw_button(pygame.Rect(panel.right - 168, panel.y + 12, 150, 42),
                    "SEE RESULTS" if last else "NEXT CASE", "primary", next_question,
                    F["small_b"], icon_arrow_right)
        draw_wrapped_fit(question["explanation"], EXPLAIN_FONTS, NAVY,
                         pygame.Rect(panel.x + 28, panel.y + 56, panel.w - 56, panel.h - 56 - 12),
                         line_gap=2)
    else:
        draw_card(panel, radius=16, blur=10, alpha=28, dy=4)
        icon_magnifier(screen, panel.x + 44, panel.centery, 34, NAVY)
        draw_text("Which type of learning is this case?", F["body_b"], NAVY,
                  panel.x + 84, panel.centery - 12, "midleft")
        draw_text("Click an answer, or press 1, 2 or 3 on the keyboard.", F["small"], GREY,
                  panel.x + 84, panel.centery + 14, "midleft")


# ==================================================
# SCREEN: RESULTS / LEADERBOARD
# ==================================================

def draw_results():
    draw_background()
    ranked = sorted(participants, key=lambda p: p["score"], reverse=True)
    n = len(ranked)
    total_points = len(questions) * 10
    offset = (4 - n) * 26

    draw_text("CASE FILES CLOSED!", F["h1"], NAVY, WIDTH // 2, 42 + offset // 2)
    draw_text("Final leaderboard", F["body"], GREY, WIDTH // 2, 76 + offset // 2)

    left, width = 175, 700
    y = 102 + offset

    # ---- winner hero card ----
    winner = ranked[0]
    hero = pygame.Rect(left, y, width, 118)
    draw_card(hero, fill=NAVY, border=None, radius=24, blur=18, alpha=60)
    pygame.draw.circle(screen, ORANGE, (hero.x + 70, hero.centery), 40)
    icon_crown(screen, hero.x + 70, hero.centery + 2, 52, WHITE)
    draw_text("WINNER", F["tiny"], ORANGE, hero.x + 134, hero.y + 34, "midleft")
    draw_text(ellipsize(winner["name"], F["title"], 360), F["title"], WHITE,
              hero.x + 134, hero.y + 72, "midleft")
    draw_text(str(winner["score"]), F["title"], ORANGE, hero.right - 110, hero.y + 52, "midright")
    draw_text(f"/ {total_points}", F["body"], (190, 200, 225), hero.right - 100, hero.y + 62, "midleft")
    draw_text("points", F["small"], (190, 200, 225), hero.right - 110, hero.y + 90, "midright")
    y = hero.bottom + 16

    # ---- leaderboard ----
    board = draw_card(pygame.Rect(left, y, width, 38 + n * 52 + 10))
    draw_text("LEADERBOARD", F["tiny"], GREY, board.x + 24, board.y + 22, "midleft")
    rank_colours = [GOLD, SILVER, BRONZE]
    for i, p in enumerate(ranked):
        row = pygame.Rect(board.x + 10, board.y + 38 + i * 52, board.w - 20, 48)
        if i == 0:
            pygame.draw.rect(screen, ORANGE_LIGHT, row, border_radius=12)
            pygame.draw.rect(screen, ORANGE, row, 2, border_radius=12)
        badge = rank_colours[i] if i < 3 else LIGHT_GREY
        pygame.draw.circle(screen, badge, (row.x + 30, row.centery), 17)
        draw_text(str(i + 1), F["body_b"], WHITE if i < 3 else NAVY, row.x + 30, row.centery)
        name_rect = draw_text(ellipsize(p["name"], F["body_b"], 250), F["body_b"], NAVY,
                              row.x + 62, row.centery, "midleft")
        if i == 0:
            icon_crown(screen, name_rect.right + 18, row.centery, 20, GOLD)
        draw_pill(p["type"].upper(), F["tiny"], NAVY, LIGHT_BLUE, 470, row.centery,
                  "midleft", pad=10, height=22)
        draw_text(f"{p['correct']} of {p['turns']} correct", F["small"], GREY,
                  row.right - 150, row.centery, "midright")
        draw_text(f"{p['score']} / {total_points}", F["body_b"], NAVY, row.right - 16,
                  row.centery, "midright")
    y = board.bottom + 16

    # ---- performance summary ----
    played = len(case_results)
    correct = sum(p["correct"] for p in participants)
    accuracy = round(100 * correct / played) if played else 0
    tiles = [("CASES PLAYED", str(played), NAVY),
             ("CORRECT ANSWERS", f"{correct}", GREEN),
             ("OVERALL ACCURACY", f"{accuracy}%", ORANGE_DARK)]
    tile_w = (width - 2 * 16) // 3
    for i, (label, value, colour) in enumerate(tiles):
        tile = draw_card(pygame.Rect(left + i * (tile_w + 16), y, tile_w, 68), radius=16,
                         blur=10, alpha=28, dy=4)
        draw_text(value, F["h1"], colour, tile.x + 22, tile.y + 26, "midleft")
        draw_text(label, F["tiny"], GREY, tile.x + 22, tile.y + 54, "midleft")
    y += 68 + 16

    draw_inline_items([f"{game_mode} mode", f"{difficulty} level",
                       f"Questions: {question_source}"], y + 8, F["small"], GREY)
    y += 36

    draw_button(pygame.Rect(WIDTH // 2 - 256, y, 244, 56), "PLAY AGAIN", "primary",
                start_match, F["h2"], icon_arrow_right)
    draw_button(pygame.Rect(WIDTH // 2 + 12, y, 244, 56), "MAIN MENU", "secondary",
                go_menu, F["h2"])


# ==================================================
# EVENT HANDLING AND MAIN LOOP
# ==================================================

SCREENS = {
    "menu": draw_menu,
    "setup": draw_setup,
    "loading": draw_loading,
    "game": draw_game,
    "result": draw_results,
}


def handle_key(event):
    """Keyboard: name entry on the setup screen, shortcuts during the game."""
    global active_input, input_fresh

    if current_screen == "setup":
        total = total_participants()

        if event.key == pygame.K_TAB:
            if active_input is None:
                focus_field(0)
            else:
                focus_field((active_input + 1) % total)
            return

        if active_input is None or active_input >= total:
            return

        if event.key == pygame.K_BACKSPACE:
            if input_fresh:
                names[active_input] = ""
                input_fresh = False
            else:
                names[active_input] = names[active_input][:-1]

        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
            active_input = None

        elif event.unicode and event.unicode.isprintable():
            if input_fresh:
                names[active_input] = ""
                input_fresh = False
            if len(names[active_input]) < 18:
                names[active_input] += event.unicode

    elif current_screen == "game":
        answer_keys = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2,
                       pygame.K_KP1: 0, pygame.K_KP2: 1, pygame.K_KP3: 2}
        if event.key in answer_keys:
            submit_answer(answer_keys[event.key])
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            next_question()


def handle_click(position):
    global active_input
    for rect, callback in reversed(hotspots):
        if rect.collidepoint(position):
            callback()
            return
    if current_screen == "setup":
        active_input = None          # clicking empty space leaves the text box


def update_cursor():
    global _cursor_is_hand
    over = any(rect.collidepoint(mouse_pos) for rect, _ in hotspots)
    if over != _cursor_is_hand:
        _cursor_is_hand = over
        try:
            pygame.mouse.set_cursor(
                pygame.SYSTEM_CURSOR_HAND if over else pygame.SYSTEM_CURSOR_ARROW)
        except Exception:
            pass


_fade_surface = pygame.Surface((WIDTH, HEIGHT))
_fade_surface.fill(BG)


def draw_transition(now):
    elapsed = now - transition_start
    if 0 <= elapsed < FADE_MS:
        _fade_surface.set_alpha(int(255 * (1 - elapsed / FADE_MS) ** 1.6))
        screen.blit(_fade_surface, (0, 0))


def frame():
    """One iteration: events, game-state update, drawing."""
    global running, mouse_pos, mouse_down

    mouse_pos = pygame.mouse.get_pos()
    mouse_down = pygame.mouse.get_pressed()[0]

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            handle_key(event)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            handle_click(event.pos)

    now = pygame.time.get_ticks()
    update_game_state(now)

    hotspots.clear()
    SCREENS[current_screen]()
    draw_transition(now)
    update_cursor()

    pygame.display.flip()
    clock.tick(60)


def main():
    while running:
        frame()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()