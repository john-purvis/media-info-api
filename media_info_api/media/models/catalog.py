# media_info_api/media/models/catalog.py
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import validates

from media_info_api.common.extensions import media_db
from media_info_api.common.utils import parse_to_naive_utc


class Catalog(media_db.Model):
    __tablename__ = "catalog"
    id = media_db.Column(media_db.Integer, primary_key=True)
    user_id = media_db.Column(media_db.Integer, media_db.ForeignKey("users.id"), nullable=False)
    media_id = media_db.Column(media_db.Integer, media_db.ForeignKey("media.id"), nullable=False, unique=True)
    date_created = media_db.Column(media_db.DateTime(timezone=True), nullable=False, server_default=func.now())
    date_archived = media_db.Column(media_db.DateTime(timezone=True), nullable=True)
    location = media_db.Column(media_db.Text, nullable=True)
    label = media_db.Column(media_db.Text, nullable=True)
    file_media = media_db.Column(media_db.Text, nullable=True)
    file_media_nfo = media_db.Column(media_db.Text, nullable=True)
    file_media_img = media_db.Column(media_db.Text, nullable=True)
    path_media_rel = media_db.Column(media_db.Text, nullable=True)
    path_media_sub = media_db.Column(media_db.Text, nullable=True)
    path_media_img = media_db.Column(media_db.Text, nullable=True)

    user = media_db.relationship("User", back_populates="catalog_items")
    # Set uselist=False if one Catalog item will ONLY ever have one Media row:
    media = media_db.relationship("Media", back_populates="catalog")

    @validates("date_created")
    def validate_date_created(self, key, value):
        # Allow actual datetime objects to pass straight through
        if isinstance(value, datetime):
            return value
        parsed = parse_to_naive_utc(value)
        if not parsed:
            raise ValueError(f"catalog date_created -> invalid datetime string: {value}")
        return parsed

    @validates("date_archived")
    def validate_date_archived(self, key, value):
        # Allow actual datetime objects to pass straight through
        if isinstance(value, datetime):
            return value
        parsed = parse_to_naive_utc(value)
        if not parsed:
            raise ValueError(f"catalog date_archived -> invalid datetime string: {value}")
        return parsed