from sqlalchemy.orm import Session
from src.db.models.channel import Channel
from src.db.models.preference import UserChannelPreference


def get_channels_by_names(db: Session, names: list[str]):
    return db.query(Channel).filter(Channel.name.in_(names)).all()


def get_existing_preferences(db: Session, user_id, channel_ids: list):
    return (
        db.query(UserChannelPreference)
        .filter(
            UserChannelPreference.user_id == user_id,
            UserChannelPreference.channel_id.in_(channel_ids),
        )
        .all()
    )


def create_preferences(db: Session, prefs: list[UserChannelPreference]):
    for p in prefs:
        db.add(p)


def get_user_preferences(db: Session, user_id):
    return db.query(UserChannelPreference).filter_by(user_id=user_id).all()


def get_user_preferences_with_channels(db: Session, user_id):
    return (
        db.query(Channel.name, UserChannelPreference.is_enabled)
        .join(UserChannelPreference, Channel.id == UserChannelPreference.channel_id)
        .filter(UserChannelPreference.user_id == user_id)
        .all()
    )
