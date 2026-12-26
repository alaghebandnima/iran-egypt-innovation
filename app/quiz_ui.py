"""Only the quiz fragment reruns on a move. Its clock and key stay on the server."""
from pathlib import Path
import sqlite3

import streamlit as st
from quiz import advance, snapshot, standings, start, summary, LIMIT, PAUSE

ASSETS = Path(__file__).parent / 'assets' / 'game'


def asset(name):
    return (ASSETS / name).read_text(encoding='utf-8')


arena = st.components.v2.component(
    'innovation_battle',
    html='<div id="arena"></div><dialog id="battle" aria-label="Innovation"></dialog>',
    css=asset('game.css'), js=asset('game.js'),
)
CUP = asset('cup.svg')


def receive():
    state = st.session_state
    event = state.get('quiz_arena', {}).get('move')
    if not isinstance(event, dict):
        return
    g = state.get('battle')
    kind = event.get('kind')
    state.quiz_board_requested = kind == 'board'
    state.quiz_seq = state.get('quiz_seq', 0) + 1
    state.quiz_feedback = None
    state.quiz_error = ''
    if kind == 'start':
        try:
            state.battle = start(event.get('name'), state.get('previous_quiz'))
            state.previous_quiz = state.battle['order']
        except ValueError:
            state.quiz_error = 'name'
    elif kind == 'home' and g and event.get('id') == g['id']:
        state.battle = None
    elif kind in ('pick', 'end') and g:
        state.quiz_feedback = advance(g, event)


@st.fragment
def render_quiz(lang, dark):
    state = st.session_state
    g = state.get('battle')
    rows, rank = [], None
    error = state.get('quiz_error', '')
    finished = bool(g and g['done'])
    if finished or (not g and state.get('quiz_board_requested')):
        state.quiz_board_requested = False
        try:
            rows, rank = standings(summary(g) if finished else None,
                                   save=finished and not g.get('saved'))
            if finished:
                g['saved'] = True
        except (OSError, sqlite3.Error):
            error = 'storage'
    payload = dict(lang=lang, dark=dark, limit=LIMIT, pause=PAUSE,
                   seq=state.get('quiz_seq', 0), feedback=state.get('quiz_feedback'),
                   game=snapshot(g, lang) if g else None, rows=rows, rank=rank,
                   error=error, art=CUP if not g or finished else '')
    arena(key='quiz_arena', data=payload, on_move_change=receive)
