from aiogram.fsm.state import State, StatesGroup


class Registration(StatesGroup):
    name = State()
    age = State()
    gender = State()
    looking_for = State()
    city = State()
    photo = State()
    bio = State()


class ProfileEdit(StatesGroup):
    field = State()     # Which field is being edited
    name = State()
    age = State()
    city = State()
    bio = State()
    photo = State()


class ReportState(StatesGroup):
    reason = State()
    target_user_id = State()


class AdminState(StatesGroup):
    ban_user = State()
    unban_user = State()
