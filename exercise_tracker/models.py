from datetime import datetime, timezone

from . import db


def utcnow():
    return datetime.now(timezone.utc)


class ProgressMixin:
    @property
    def total_exercises(self):
        raise NotImplementedError

    @property
    def solved_exercises(self):
        raise NotImplementedError

    @property
    def completion_percentage(self):
        return (self.solved_exercises / self.total_exercises * 100) if self.total_exercises else 0.0


class Subject(ProgressMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), unique=True, nullable=False)
    slug = db.Column(db.String(180), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    books = db.relationship("Book", back_populates="subject", cascade="all, delete-orphan", lazy="selectin")

    @property
    def total_exercises(self):
        return sum(book.total_exercises for book in self.books)

    @property
    def solved_exercises(self):
        return sum(book.solved_exercises for book in self.books)


class Book(ProgressMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id", ondelete="RESTRICT"), nullable=False, index=True)
    title = db.Column(db.String(240), nullable=False)
    short_title = db.Column(db.String(120))
    author = db.Column(db.String(160))
    edition = db.Column(db.String(80))
    units = db.Column(db.String(80))
    description = db.Column(db.Text)
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    subject = db.relationship("Subject", back_populates="books")
    chapters = db.relationship(
        "Chapter", back_populates="book", cascade="all, delete-orphan", lazy="selectin",
        order_by="Chapter.sort_order, Chapter.id",
    )

    @property
    def display_title(self):
        return self.short_title or self.title

    @property
    def total_exercises(self):
        return sum(chapter.total_exercises for chapter in self.chapters)

    @property
    def solved_exercises(self):
        return sum(chapter.solved_exercises for chapter in self.chapters)


class Chapter(ProgressMixin, db.Model):
    __table_args__ = (db.UniqueConstraint("book_id", "number", name="uq_chapter_book_number"),)
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey("book.id", ondelete="CASCADE"), nullable=False, index=True)
    number = db.Column(db.String(80), nullable=False)
    title = db.Column(db.String(200))
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    book = db.relationship("Book", back_populates="chapters")
    exercises = db.relationship(
        "Exercise", back_populates="chapter", cascade="all, delete-orphan", lazy="selectin",
        order_by="Exercise.sort_order, Exercise.id",
    )

    @property
    def display_name(self):
        return f"Chapter {self.number}" + (f" — {self.title}" if self.title else "")

    @property
    def total_exercises(self):
        return len(self.exercises)

    @property
    def solved_exercises(self):
        return sum(exercise.solved for exercise in self.exercises)


class Exercise(db.Model):
    __table_args__ = (db.UniqueConstraint("chapter_id", "identifier", name="uq_exercise_chapter_identifier"),)
    id = db.Column(db.Integer, primary_key=True)
    chapter_id = db.Column(db.Integer, db.ForeignKey("chapter.id", ondelete="CASCADE"), nullable=False, index=True)
    identifier = db.Column(db.String(100), nullable=False)
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    solved = db.Column(db.Boolean, default=False, nullable=False)
    solved_at = db.Column(db.DateTime(timezone=True))
    solution_text = db.Column(db.Text, default="", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    chapter = db.relationship("Chapter", back_populates="exercises")
    images = db.relationship(
        "ExerciseImage", back_populates="exercise", cascade="all, delete-orphan", lazy="selectin",
        order_by="ExerciseImage.sort_order, ExerciseImage.id",
    )
    random_draw = db.relationship(
        "RandomExerciseDraw", back_populates="exercise", cascade="all, delete-orphan",
        uselist=False, lazy="selectin",
    )


class ExerciseImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exercise_id = db.Column(db.Integer, db.ForeignKey("exercise.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = db.Column(db.String(255), unique=True, nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    uploaded_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    exercise = db.relationship("Exercise", back_populates="images")


class RandomExerciseDraw(db.Model):
    __table_args__ = (
        db.UniqueConstraint("exercise_id", name="uq_random_exercise_draw_exercise_id"),
        db.Index("ix_random_exercise_draw_batch_id", "batch_id"),
    )
    id = db.Column(db.Integer, primary_key=True)
    exercise_id = db.Column(
        db.Integer, db.ForeignKey("exercise.id", ondelete="CASCADE"), nullable=False,
    )
    drawn_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    batch_id = db.Column(db.String(36), nullable=False)
    source_scope_type = db.Column(db.String(20))
    source_scope_id = db.Column(db.Integer)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    exercise = db.relationship("Exercise", back_populates="random_draw")
