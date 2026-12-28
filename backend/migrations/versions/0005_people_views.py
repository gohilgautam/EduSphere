"""people views: one read-only list per role, for looking at the data in a tool such as pgAdmin

The accounts stay in users. These views hold no data of their own, so they are always up to date.
"""
from alembic import op


revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None

STAFF = {
    'all_school_admins': 'school_admin',
    'all_principals': 'principal',
    'all_vice_principals': 'vice_principal',
    'all_teachers': 'teacher',
    'all_accountants': 'accountant',
    'all_receptionists': 'receptionist',
    'all_librarians': 'librarian',
    'all_transport_managers': 'transport_manager',
    'all_hostel_wardens': 'hostel_warden',
}


def upgrade():
    for view, role in STAFF.items():
        op.execute(f"""
            CREATE VIEW campusly.{view} AS
            SELECT u.id AS user_id, sc.name AS school, u.full_name, u.username,
                   coalesce(u.email, s.email) AS email, coalesce(u.phone, s.phone) AS phone,
                   u.status AS account_status, s.employee_no, s.position, s.department, s.joined_on,
                   s.status AS staff_status, u.last_login_at
            FROM campusly.users u
            LEFT JOIN campusly.staff s ON s.user_id = u.id
            LEFT JOIN campusly.schools sc ON sc.id = u.school_id
            WHERE u.role = '{role}'
            ORDER BY sc.name, u.full_name""")

    # Students and parents also show records that have no sign-in account yet.
    op.execute("""
        CREATE VIEW campusly.all_students AS
        SELECT st.id AS student_id, u.id AS user_id, sc.name AS school,
               coalesce(st.full_name, u.full_name) AS full_name, st.admission_no, se.name AS section,
               st.date_of_birth, st.gender, coalesce(st.phone, u.phone) AS phone, u.email, st.address,
               st.status AS student_status, u.username, u.status AS account_status, u.last_login_at
        FROM campusly.users u
        FULL JOIN campusly.students st ON st.user_id = u.id
        LEFT JOIN campusly.sections se ON se.id = st.section_id
        LEFT JOIN campusly.schools sc ON sc.id = coalesce(st.school_id, u.school_id)
        WHERE st.id IS NOT NULL OR u.role = 'student'
        ORDER BY sc.name, coalesce(st.full_name, u.full_name)""")
    op.execute("""
        CREATE VIEW campusly.all_parents AS
        SELECT u.id AS user_id, sc.name AS school, coalesce(u.full_name, g.name) AS full_name, g.relationship,
               st.full_name AS child, st.admission_no AS child_admission_no, se.name AS child_section,
               coalesce(u.phone, g.phone) AS phone, coalesce(u.email, g.email) AS email,
               u.username, u.status AS account_status, u.last_login_at
        FROM campusly.users u
        FULL JOIN campusly.guardians g ON g.user_id = u.id
        LEFT JOIN campusly.students st ON st.id = g.student_id
        LEFT JOIN campusly.sections se ON se.id = st.section_id
        LEFT JOIN campusly.schools sc ON sc.id = coalesce(g.school_id, u.school_id)
        WHERE g.id IS NOT NULL OR u.role = 'parent'
        ORDER BY sc.name, coalesce(u.full_name, g.name), st.full_name""")


def downgrade():
    for view in [*STAFF, 'all_students', 'all_parents']:
        op.execute(f'DROP VIEW campusly.{view}')
