# media_info_api/media/models/media.py


from media_info_api.common.extensions import media_db


class Media(media_db.Model):
    __tablename__ = "media"
    id = media_db.Column(media_db.Integer, primary_key=True)
    user_id = media_db.Column(media_db.Integer, media_db.ForeignKey("users.id"), nullable=False)
    type = media_db.Column(media_db.Text, nullable=False)
    title = media_db.Column(media_db.Text, nullable=False, unique=True)
    year = media_db.Column(media_db.Integer, nullable=True)
    duration = media_db.Column(media_db.Integer, nullable=True)
    certificate = media_db.Column(media_db.Text, nullable=True)
    genres = media_db.Column(media_db.Text, nullable=True)
    description = media_db.Column(media_db.Text, nullable=True)
    imdb_id = media_db.Column(media_db.Text, nullable=True, unique=True)
    tmdb_id = media_db.Column(media_db.Text, nullable=True, unique=True)
    wiki_id = media_db.Column(media_db.Text, nullable=True, unique=True)

    user = media_db.relationship("User", back_populates="media_items")
    # Set uselist=False if one Media item will ONLY ever have one Catalog row:
    catalog = media_db.relationship("Catalog", back_populates="media", uselist=False, cascade="all, delete-orphan")
