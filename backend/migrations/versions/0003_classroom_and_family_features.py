"""classroom and family features"""
from alembic import op
import sqlalchemy as sa


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('chat_messages',
    sa.Column('sender_id', sa.Integer(), nullable=False),
    sa.Column('recipient_id', sa.Integer(), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['recipient_id'], ['campusly.users.id'], name=op.f('fk_chat_messages_recipient_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_chat_messages_school_id')),
    sa.ForeignKeyConstraint(['sender_id'], ['campusly.users.id'], name=op.f('fk_chat_messages_sender_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_chat_messages')),
    schema='campusly'
    )
    op.create_index(op.f('ix_chat_messages_recipient_id'), 'chat_messages', ['recipient_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_chat_messages_school_id'), 'chat_messages', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_chat_messages_sender_id'), 'chat_messages', ['sender_id'], unique=False, schema='campusly')
    op.create_table('complaints',
    sa.Column('kind', sa.String(length=30), nullable=False),
    sa.Column('subject', sa.String(length=200), nullable=False),
    sa.Column('details', sa.Text(), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('reply', sa.Text(), nullable=True),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['created_by_id'], ['campusly.users.id'], name=op.f('fk_complaints_created_by_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_complaints_school_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_complaints')),
    schema='campusly'
    )
    op.create_index(op.f('ix_complaints_created_by_id'), 'complaints', ['created_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_complaints_school_id'), 'complaints', ['school_id'], unique=False, schema='campusly')
    op.create_table('questions',
    sa.Column('question', sa.Text(), nullable=False),
    sa.Column('subject_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=30), nullable=False),
    sa.Column('option_a', sa.String(length=300), nullable=True),
    sa.Column('option_b', sa.String(length=300), nullable=True),
    sa.Column('option_c', sa.String(length=300), nullable=True),
    sa.Column('option_d', sa.String(length=300), nullable=True),
    sa.Column('answer', sa.String(length=30), nullable=True),
    sa.Column('marks', sa.Integer(), nullable=False),
    sa.Column('topic', sa.String(length=100), nullable=True),
    sa.Column('difficulty', sa.String(length=30), nullable=False),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['created_by_id'], ['campusly.users.id'], name=op.f('fk_questions_created_by_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_questions_school_id')),
    sa.ForeignKeyConstraint(['subject_id'], ['campusly.subjects.id'], name=op.f('fk_questions_subject_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_questions')),
    schema='campusly'
    )
    op.create_index(op.f('ix_questions_created_by_id'), 'questions', ['created_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_questions_school_id'), 'questions', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_questions_subject_id'), 'questions', ['subject_id'], unique=False, schema='campusly')
    op.create_table('clubs',
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('about', sa.Text(), nullable=True),
    sa.Column('staff_id', sa.Integer(), nullable=True),
    sa.Column('meets', sa.String(length=120), nullable=True),
    sa.Column('places', sa.Integer(), nullable=True),
    sa.Column('is_open', sa.Boolean(), nullable=False),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_clubs_school_id')),
    sa.ForeignKeyConstraint(['staff_id'], ['campusly.staff.id'], name=op.f('fk_clubs_staff_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_clubs')),
    schema='campusly'
    )
    op.create_index(op.f('ix_clubs_school_id'), 'clubs', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_clubs_staff_id'), 'clubs', ['staff_id'], unique=False, schema='campusly')
    op.create_table('consent_forms',
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('details', sa.Text(), nullable=False),
    sa.Column('section_id', sa.Integer(), nullable=True),
    sa.Column('due_on', sa.Date(), nullable=False),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['created_by_id'], ['campusly.users.id'], name=op.f('fk_consent_forms_created_by_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_consent_forms_school_id')),
    sa.ForeignKeyConstraint(['section_id'], ['campusly.sections.id'], name=op.f('fk_consent_forms_section_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_consent_forms')),
    schema='campusly'
    )
    op.create_index(op.f('ix_consent_forms_created_by_id'), 'consent_forms', ['created_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_consent_forms_school_id'), 'consent_forms', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_consent_forms_section_id'), 'consent_forms', ['section_id'], unique=False, schema='campusly')
    op.create_table('lesson_plans',
    sa.Column('topic', sa.String(length=200), nullable=False),
    sa.Column('section_id', sa.Integer(), nullable=False),
    sa.Column('subject_id', sa.Integer(), nullable=False),
    sa.Column('week_start', sa.Date(), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('objectives', sa.Text(), nullable=True),
    sa.Column('activities', sa.Text(), nullable=True),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['created_by_id'], ['campusly.users.id'], name=op.f('fk_lesson_plans_created_by_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_lesson_plans_school_id')),
    sa.ForeignKeyConstraint(['section_id'], ['campusly.sections.id'], name=op.f('fk_lesson_plans_section_id')),
    sa.ForeignKeyConstraint(['subject_id'], ['campusly.subjects.id'], name=op.f('fk_lesson_plans_subject_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_lesson_plans')),
    schema='campusly'
    )
    op.create_index(op.f('ix_lesson_plans_created_by_id'), 'lesson_plans', ['created_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_lesson_plans_school_id'), 'lesson_plans', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_lesson_plans_section_id'), 'lesson_plans', ['section_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_lesson_plans_subject_id'), 'lesson_plans', ['subject_id'], unique=False, schema='campusly')
    op.create_table('quizzes',
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('section_id', sa.Integer(), nullable=False),
    sa.Column('subject_id', sa.Integer(), nullable=False),
    sa.Column('minutes', sa.Integer(), nullable=False),
    sa.Column('opens_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('closes_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['created_by_id'], ['campusly.users.id'], name=op.f('fk_quizzes_created_by_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_quizzes_school_id')),
    sa.ForeignKeyConstraint(['section_id'], ['campusly.sections.id'], name=op.f('fk_quizzes_section_id')),
    sa.ForeignKeyConstraint(['subject_id'], ['campusly.subjects.id'], name=op.f('fk_quizzes_subject_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_quizzes')),
    schema='campusly'
    )
    op.create_index(op.f('ix_quizzes_created_by_id'), 'quizzes', ['created_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_quizzes_school_id'), 'quizzes', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_quizzes_section_id'), 'quizzes', ['section_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_quizzes_subject_id'), 'quizzes', ['subject_id'], unique=False, schema='campusly')
    op.create_table('achievements',
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=100), nullable=False),
    sa.Column('kind', sa.String(length=30), nullable=False),
    sa.Column('reason', sa.String(length=300), nullable=True),
    sa.Column('awarded_on', sa.Date(), nullable=True),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['created_by_id'], ['campusly.users.id'], name=op.f('fk_achievements_created_by_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_achievements_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_achievements_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_achievements')),
    schema='campusly'
    )
    op.create_index(op.f('ix_achievements_created_by_id'), 'achievements', ['created_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_achievements_school_id'), 'achievements', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_achievements_student_id'), 'achievements', ['student_id'], unique=False, schema='campusly')
    op.create_table('behavior_notes',
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=30), nullable=False),
    sa.Column('note', sa.Text(), nullable=False),
    sa.Column('shared', sa.Boolean(), nullable=False),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['created_by_id'], ['campusly.users.id'], name=op.f('fk_behavior_notes_created_by_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_behavior_notes_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_behavior_notes_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_behavior_notes')),
    schema='campusly'
    )
    op.create_index(op.f('ix_behavior_notes_created_by_id'), 'behavior_notes', ['created_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_behavior_notes_school_id'), 'behavior_notes', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_behavior_notes_student_id'), 'behavior_notes', ['student_id'], unique=False, schema='campusly')
    op.create_table('book_reservations',
    sa.Column('book_id', sa.Integer(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['book_id'], ['campusly.books.id'], name=op.f('fk_book_reservations_book_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_book_reservations_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_book_reservations_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_book_reservations')),
    schema='campusly'
    )
    op.create_index(op.f('ix_book_reservations_book_id'), 'book_reservations', ['book_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_book_reservations_school_id'), 'book_reservations', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_book_reservations_student_id'), 'book_reservations', ['student_id'], unique=False, schema='campusly')
    op.create_table('club_members',
    sa.Column('club_id', sa.Integer(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['club_id'], ['campusly.clubs.id'], name=op.f('fk_club_members_club_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_club_members_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_club_members_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_club_members')),
    sa.UniqueConstraint('club_id', 'student_id', name=op.f('uq_club_members_club_id_student_id')),
    schema='campusly'
    )
    op.create_index(op.f('ix_club_members_club_id'), 'club_members', ['club_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_club_members_school_id'), 'club_members', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_club_members_student_id'), 'club_members', ['student_id'], unique=False, schema='campusly')
    op.create_table('consent_replies',
    sa.Column('form_id', sa.Integer(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('answer', sa.String(length=30), nullable=False),
    sa.Column('signed_name', sa.String(length=120), nullable=False),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['created_by_id'], ['campusly.users.id'], name=op.f('fk_consent_replies_created_by_id')),
    sa.ForeignKeyConstraint(['form_id'], ['campusly.consent_forms.id'], name=op.f('fk_consent_replies_form_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_consent_replies_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_consent_replies_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_consent_replies')),
    sa.UniqueConstraint('form_id', 'student_id', name=op.f('uq_consent_replies_form_id_student_id')),
    schema='campusly'
    )
    op.create_index(op.f('ix_consent_replies_created_by_id'), 'consent_replies', ['created_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_consent_replies_form_id'), 'consent_replies', ['form_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_consent_replies_school_id'), 'consent_replies', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_consent_replies_student_id'), 'consent_replies', ['student_id'], unique=False, schema='campusly')
    op.create_table('doubts',
    sa.Column('question', sa.Text(), nullable=False),
    sa.Column('subject_id', sa.Integer(), nullable=False),
    sa.Column('lesson_id', sa.Integer(), nullable=True),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('section_id', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('answer', sa.Text(), nullable=True),
    sa.Column('answered_by_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['answered_by_id'], ['campusly.users.id'], name=op.f('fk_doubts_answered_by_id')),
    sa.ForeignKeyConstraint(['lesson_id'], ['campusly.lessons.id'], name=op.f('fk_doubts_lesson_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_doubts_school_id')),
    sa.ForeignKeyConstraint(['section_id'], ['campusly.sections.id'], name=op.f('fk_doubts_section_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_doubts_student_id')),
    sa.ForeignKeyConstraint(['subject_id'], ['campusly.subjects.id'], name=op.f('fk_doubts_subject_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_doubts')),
    schema='campusly'
    )
    op.create_index(op.f('ix_doubts_answered_by_id'), 'doubts', ['answered_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_doubts_lesson_id'), 'doubts', ['lesson_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_doubts_school_id'), 'doubts', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_doubts_section_id'), 'doubts', ['section_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_doubts_student_id'), 'doubts', ['student_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_doubts_subject_id'), 'doubts', ['subject_id'], unique=False, schema='campusly')
    op.create_table('event_signups',
    sa.Column('event_id', sa.Integer(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['event_id'], ['campusly.events.id'], name=op.f('fk_event_signups_event_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_event_signups_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_event_signups_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_event_signups')),
    sa.UniqueConstraint('event_id', 'student_id', name=op.f('uq_event_signups_event_id_student_id')),
    schema='campusly'
    )
    op.create_index(op.f('ix_event_signups_event_id'), 'event_signups', ['event_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_event_signups_school_id'), 'event_signups', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_event_signups_student_id'), 'event_signups', ['student_id'], unique=False, schema='campusly')
    op.create_table('health_records',
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('allergies', sa.Text(), nullable=True),
    sa.Column('conditions', sa.Text(), nullable=True),
    sa.Column('medicines', sa.Text(), nullable=True),
    sa.Column('emergency_name', sa.String(length=120), nullable=False),
    sa.Column('emergency_phone', sa.String(length=20), nullable=False),
    sa.Column('doctor', sa.String(length=120), nullable=True),
    sa.Column('doctor_phone', sa.String(length=20), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_health_records_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_health_records_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_health_records')),
    sa.UniqueConstraint('student_id', name=op.f('uq_health_records_student_id')),
    schema='campusly'
    )
    op.create_index(op.f('ix_health_records_school_id'), 'health_records', ['school_id'], unique=False, schema='campusly')
    op.create_table('meeting_slots',
    sa.Column('staff_id', sa.Integer(), nullable=False),
    sa.Column('date', sa.Date(), nullable=False),
    sa.Column('start_time', sa.Time(), nullable=False),
    sa.Column('end_time', sa.Time(), nullable=False),
    sa.Column('place', sa.String(length=120), nullable=True),
    sa.Column('student_id', sa.Integer(), nullable=True),
    sa.Column('booked_by_id', sa.Integer(), nullable=True),
    sa.Column('topic', sa.String(length=300), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['booked_by_id'], ['campusly.users.id'], name=op.f('fk_meeting_slots_booked_by_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_meeting_slots_school_id')),
    sa.ForeignKeyConstraint(['staff_id'], ['campusly.staff.id'], name=op.f('fk_meeting_slots_staff_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_meeting_slots_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_meeting_slots')),
    sa.UniqueConstraint('staff_id', 'date', 'start_time', name=op.f('uq_meeting_slots_staff_id_date_start_time')),
    schema='campusly'
    )
    op.create_index(op.f('ix_meeting_slots_booked_by_id'), 'meeting_slots', ['booked_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_meeting_slots_school_id'), 'meeting_slots', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_meeting_slots_staff_id'), 'meeting_slots', ['staff_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_meeting_slots_student_id'), 'meeting_slots', ['student_id'], unique=False, schema='campusly')
    op.create_table('paper_questions',
    sa.Column('paper_id', sa.Integer(), nullable=False),
    sa.Column('question_id', sa.Integer(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['paper_id'], ['campusly.exam_papers.id'], name=op.f('fk_paper_questions_paper_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['question_id'], ['campusly.questions.id'], name=op.f('fk_paper_questions_question_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_paper_questions_school_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_paper_questions')),
    sa.UniqueConstraint('paper_id', 'question_id', name=op.f('uq_paper_questions_paper_id_question_id')),
    schema='campusly'
    )
    op.create_index(op.f('ix_paper_questions_paper_id'), 'paper_questions', ['paper_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_paper_questions_question_id'), 'paper_questions', ['question_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_paper_questions_school_id'), 'paper_questions', ['school_id'], unique=False, schema='campusly')
    op.create_table('quiz_attempts',
    sa.Column('quiz_id', sa.Integer(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('answers', sa.JSON(), nullable=False),
    sa.Column('score', sa.Integer(), nullable=True),
    sa.Column('out_of', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['quiz_id'], ['campusly.quizzes.id'], name=op.f('fk_quiz_attempts_quiz_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_quiz_attempts_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_quiz_attempts_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_quiz_attempts')),
    sa.UniqueConstraint('quiz_id', 'student_id', name=op.f('uq_quiz_attempts_quiz_id_student_id')),
    schema='campusly'
    )
    op.create_index(op.f('ix_quiz_attempts_quiz_id'), 'quiz_attempts', ['quiz_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_quiz_attempts_school_id'), 'quiz_attempts', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_quiz_attempts_student_id'), 'quiz_attempts', ['student_id'], unique=False, schema='campusly')
    op.create_table('quiz_questions',
    sa.Column('quiz_id', sa.Integer(), nullable=False),
    sa.Column('question_id', sa.Integer(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['question_id'], ['campusly.questions.id'], name=op.f('fk_quiz_questions_question_id')),
    sa.ForeignKeyConstraint(['quiz_id'], ['campusly.quizzes.id'], name=op.f('fk_quiz_questions_quiz_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_quiz_questions_school_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_quiz_questions')),
    sa.UniqueConstraint('quiz_id', 'question_id', name=op.f('uq_quiz_questions_quiz_id_question_id')),
    schema='campusly'
    )
    op.create_index(op.f('ix_quiz_questions_question_id'), 'quiz_questions', ['question_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_quiz_questions_quiz_id'), 'quiz_questions', ['quiz_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_quiz_questions_school_id'), 'quiz_questions', ['school_id'], unique=False, schema='campusly')
    op.create_table('report_remarks',
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('exam_id', sa.Integer(), nullable=False),
    sa.Column('remark', sa.Text(), nullable=False),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['created_by_id'], ['campusly.users.id'], name=op.f('fk_report_remarks_created_by_id')),
    sa.ForeignKeyConstraint(['exam_id'], ['campusly.exams.id'], name=op.f('fk_report_remarks_exam_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_report_remarks_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_report_remarks_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_report_remarks')),
    sa.UniqueConstraint('student_id', 'exam_id', 'created_by_id', name=op.f('uq_report_remarks_student_id_exam_id_created_by_id')),
    schema='campusly'
    )
    op.create_index(op.f('ix_report_remarks_created_by_id'), 'report_remarks', ['created_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_report_remarks_exam_id'), 'report_remarks', ['exam_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_report_remarks_school_id'), 'report_remarks', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_report_remarks_student_id'), 'report_remarks', ['student_id'], unique=False, schema='campusly')
    op.create_table('student_leaves',
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('start_date', sa.Date(), nullable=False),
    sa.Column('end_date', sa.Date(), nullable=False),
    sa.Column('reason', sa.Text(), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['created_by_id'], ['campusly.users.id'], name=op.f('fk_student_leaves_created_by_id')),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_student_leaves_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_student_leaves_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_student_leaves')),
    schema='campusly'
    )
    op.create_index(op.f('ix_student_leaves_created_by_id'), 'student_leaves', ['created_by_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_student_leaves_school_id'), 'student_leaves', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_student_leaves_student_id'), 'student_leaves', ['student_id'], unique=False, schema='campusly')
    op.create_table('study_tasks',
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('due_on', sa.Date(), nullable=False),
    sa.Column('remind_on', sa.Date(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('done', sa.Boolean(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_study_tasks_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_study_tasks_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_study_tasks')),
    schema='campusly'
    )
    op.create_index(op.f('ix_study_tasks_school_id'), 'study_tasks', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_study_tasks_student_id'), 'study_tasks', ['student_id'], unique=False, schema='campusly')
    op.create_table('substitutions',
    sa.Column('slot_id', sa.Integer(), nullable=False),
    sa.Column('date', sa.Date(), nullable=False),
    sa.Column('staff_id', sa.Integer(), nullable=False),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_substitutions_school_id')),
    sa.ForeignKeyConstraint(['slot_id'], ['campusly.timetable_slots.id'], name=op.f('fk_substitutions_slot_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['staff_id'], ['campusly.staff.id'], name=op.f('fk_substitutions_staff_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_substitutions')),
    sa.UniqueConstraint('slot_id', 'date', name=op.f('uq_substitutions_slot_id_date')),
    schema='campusly'
    )
    op.create_index(op.f('ix_substitutions_school_id'), 'substitutions', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_substitutions_slot_id'), 'substitutions', ['slot_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_substitutions_staff_id'), 'substitutions', ['staff_id'], unique=False, schema='campusly')
    op.create_table('certificate_requests',
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=30), nullable=False),
    sa.Column('reason', sa.String(length=300), nullable=True),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('certificate_id', sa.Integer(), nullable=True),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['certificate_id'], ['campusly.certificates.id'], name=op.f('fk_certificate_requests_certificate_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], name=op.f('fk_certificate_requests_school_id')),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], name=op.f('fk_certificate_requests_student_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_certificate_requests')),
    schema='campusly'
    )
    op.create_index(op.f('ix_certificate_requests_certificate_id'), 'certificate_requests', ['certificate_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_certificate_requests_school_id'), 'certificate_requests', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_certificate_requests_student_id'), 'certificate_requests', ['student_id'], unique=False, schema='campusly')
    op.add_column('events', sa.Column('signup', sa.Boolean(), nullable=False, server_default=sa.false()), schema='campusly')
    op.alter_column('events', 'signup', server_default=None, schema='campusly')
    op.add_column('events', sa.Column('places', sa.Integer(), nullable=True), schema='campusly')


def downgrade():
    op.drop_column('events', 'places', schema='campusly')
    op.drop_column('events', 'signup', schema='campusly')
    op.drop_index(op.f('ix_certificate_requests_student_id'), table_name='certificate_requests', schema='campusly')
    op.drop_index(op.f('ix_certificate_requests_school_id'), table_name='certificate_requests', schema='campusly')
    op.drop_index(op.f('ix_certificate_requests_certificate_id'), table_name='certificate_requests', schema='campusly')
    op.drop_table('certificate_requests', schema='campusly')
    op.drop_index(op.f('ix_substitutions_staff_id'), table_name='substitutions', schema='campusly')
    op.drop_index(op.f('ix_substitutions_slot_id'), table_name='substitutions', schema='campusly')
    op.drop_index(op.f('ix_substitutions_school_id'), table_name='substitutions', schema='campusly')
    op.drop_table('substitutions', schema='campusly')
    op.drop_index(op.f('ix_study_tasks_student_id'), table_name='study_tasks', schema='campusly')
    op.drop_index(op.f('ix_study_tasks_school_id'), table_name='study_tasks', schema='campusly')
    op.drop_table('study_tasks', schema='campusly')
    op.drop_index(op.f('ix_student_leaves_student_id'), table_name='student_leaves', schema='campusly')
    op.drop_index(op.f('ix_student_leaves_school_id'), table_name='student_leaves', schema='campusly')
    op.drop_index(op.f('ix_student_leaves_created_by_id'), table_name='student_leaves', schema='campusly')
    op.drop_table('student_leaves', schema='campusly')
    op.drop_index(op.f('ix_report_remarks_student_id'), table_name='report_remarks', schema='campusly')
    op.drop_index(op.f('ix_report_remarks_school_id'), table_name='report_remarks', schema='campusly')
    op.drop_index(op.f('ix_report_remarks_exam_id'), table_name='report_remarks', schema='campusly')
    op.drop_index(op.f('ix_report_remarks_created_by_id'), table_name='report_remarks', schema='campusly')
    op.drop_table('report_remarks', schema='campusly')
    op.drop_index(op.f('ix_quiz_questions_school_id'), table_name='quiz_questions', schema='campusly')
    op.drop_index(op.f('ix_quiz_questions_quiz_id'), table_name='quiz_questions', schema='campusly')
    op.drop_index(op.f('ix_quiz_questions_question_id'), table_name='quiz_questions', schema='campusly')
    op.drop_table('quiz_questions', schema='campusly')
    op.drop_index(op.f('ix_quiz_attempts_student_id'), table_name='quiz_attempts', schema='campusly')
    op.drop_index(op.f('ix_quiz_attempts_school_id'), table_name='quiz_attempts', schema='campusly')
    op.drop_index(op.f('ix_quiz_attempts_quiz_id'), table_name='quiz_attempts', schema='campusly')
    op.drop_table('quiz_attempts', schema='campusly')
    op.drop_index(op.f('ix_paper_questions_school_id'), table_name='paper_questions', schema='campusly')
    op.drop_index(op.f('ix_paper_questions_question_id'), table_name='paper_questions', schema='campusly')
    op.drop_index(op.f('ix_paper_questions_paper_id'), table_name='paper_questions', schema='campusly')
    op.drop_table('paper_questions', schema='campusly')
    op.drop_index(op.f('ix_meeting_slots_student_id'), table_name='meeting_slots', schema='campusly')
    op.drop_index(op.f('ix_meeting_slots_staff_id'), table_name='meeting_slots', schema='campusly')
    op.drop_index(op.f('ix_meeting_slots_school_id'), table_name='meeting_slots', schema='campusly')
    op.drop_index(op.f('ix_meeting_slots_booked_by_id'), table_name='meeting_slots', schema='campusly')
    op.drop_table('meeting_slots', schema='campusly')
    op.drop_index(op.f('ix_health_records_school_id'), table_name='health_records', schema='campusly')
    op.drop_table('health_records', schema='campusly')
    op.drop_index(op.f('ix_event_signups_student_id'), table_name='event_signups', schema='campusly')
    op.drop_index(op.f('ix_event_signups_school_id'), table_name='event_signups', schema='campusly')
    op.drop_index(op.f('ix_event_signups_event_id'), table_name='event_signups', schema='campusly')
    op.drop_table('event_signups', schema='campusly')
    op.drop_index(op.f('ix_doubts_subject_id'), table_name='doubts', schema='campusly')
    op.drop_index(op.f('ix_doubts_student_id'), table_name='doubts', schema='campusly')
    op.drop_index(op.f('ix_doubts_section_id'), table_name='doubts', schema='campusly')
    op.drop_index(op.f('ix_doubts_school_id'), table_name='doubts', schema='campusly')
    op.drop_index(op.f('ix_doubts_lesson_id'), table_name='doubts', schema='campusly')
    op.drop_index(op.f('ix_doubts_answered_by_id'), table_name='doubts', schema='campusly')
    op.drop_table('doubts', schema='campusly')
    op.drop_index(op.f('ix_consent_replies_student_id'), table_name='consent_replies', schema='campusly')
    op.drop_index(op.f('ix_consent_replies_school_id'), table_name='consent_replies', schema='campusly')
    op.drop_index(op.f('ix_consent_replies_form_id'), table_name='consent_replies', schema='campusly')
    op.drop_index(op.f('ix_consent_replies_created_by_id'), table_name='consent_replies', schema='campusly')
    op.drop_table('consent_replies', schema='campusly')
    op.drop_index(op.f('ix_club_members_student_id'), table_name='club_members', schema='campusly')
    op.drop_index(op.f('ix_club_members_school_id'), table_name='club_members', schema='campusly')
    op.drop_index(op.f('ix_club_members_club_id'), table_name='club_members', schema='campusly')
    op.drop_table('club_members', schema='campusly')
    op.drop_index(op.f('ix_book_reservations_student_id'), table_name='book_reservations', schema='campusly')
    op.drop_index(op.f('ix_book_reservations_school_id'), table_name='book_reservations', schema='campusly')
    op.drop_index(op.f('ix_book_reservations_book_id'), table_name='book_reservations', schema='campusly')
    op.drop_table('book_reservations', schema='campusly')
    op.drop_index(op.f('ix_behavior_notes_student_id'), table_name='behavior_notes', schema='campusly')
    op.drop_index(op.f('ix_behavior_notes_school_id'), table_name='behavior_notes', schema='campusly')
    op.drop_index(op.f('ix_behavior_notes_created_by_id'), table_name='behavior_notes', schema='campusly')
    op.drop_table('behavior_notes', schema='campusly')
    op.drop_index(op.f('ix_achievements_student_id'), table_name='achievements', schema='campusly')
    op.drop_index(op.f('ix_achievements_school_id'), table_name='achievements', schema='campusly')
    op.drop_index(op.f('ix_achievements_created_by_id'), table_name='achievements', schema='campusly')
    op.drop_table('achievements', schema='campusly')
    op.drop_index(op.f('ix_quizzes_subject_id'), table_name='quizzes', schema='campusly')
    op.drop_index(op.f('ix_quizzes_section_id'), table_name='quizzes', schema='campusly')
    op.drop_index(op.f('ix_quizzes_school_id'), table_name='quizzes', schema='campusly')
    op.drop_index(op.f('ix_quizzes_created_by_id'), table_name='quizzes', schema='campusly')
    op.drop_table('quizzes', schema='campusly')
    op.drop_index(op.f('ix_lesson_plans_subject_id'), table_name='lesson_plans', schema='campusly')
    op.drop_index(op.f('ix_lesson_plans_section_id'), table_name='lesson_plans', schema='campusly')
    op.drop_index(op.f('ix_lesson_plans_school_id'), table_name='lesson_plans', schema='campusly')
    op.drop_index(op.f('ix_lesson_plans_created_by_id'), table_name='lesson_plans', schema='campusly')
    op.drop_table('lesson_plans', schema='campusly')
    op.drop_index(op.f('ix_consent_forms_section_id'), table_name='consent_forms', schema='campusly')
    op.drop_index(op.f('ix_consent_forms_school_id'), table_name='consent_forms', schema='campusly')
    op.drop_index(op.f('ix_consent_forms_created_by_id'), table_name='consent_forms', schema='campusly')
    op.drop_table('consent_forms', schema='campusly')
    op.drop_index(op.f('ix_clubs_staff_id'), table_name='clubs', schema='campusly')
    op.drop_index(op.f('ix_clubs_school_id'), table_name='clubs', schema='campusly')
    op.drop_table('clubs', schema='campusly')
    op.drop_index(op.f('ix_questions_subject_id'), table_name='questions', schema='campusly')
    op.drop_index(op.f('ix_questions_school_id'), table_name='questions', schema='campusly')
    op.drop_index(op.f('ix_questions_created_by_id'), table_name='questions', schema='campusly')
    op.drop_table('questions', schema='campusly')
    op.drop_index(op.f('ix_complaints_school_id'), table_name='complaints', schema='campusly')
    op.drop_index(op.f('ix_complaints_created_by_id'), table_name='complaints', schema='campusly')
    op.drop_table('complaints', schema='campusly')
    op.drop_index(op.f('ix_chat_messages_sender_id'), table_name='chat_messages', schema='campusly')
    op.drop_index(op.f('ix_chat_messages_school_id'), table_name='chat_messages', schema='campusly')
    op.drop_index(op.f('ix_chat_messages_recipient_id'), table_name='chat_messages', schema='campusly')
    op.drop_table('chat_messages', schema='campusly')
