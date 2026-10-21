"""Apply the institution-confirmed retirement without deleting archive owners."""


def retire_confirmed_legacy_teacher_login(db, teacher_model):
    """Disable only the verified obsolete account; never move/delete its data.

    The immutable ID and original assignment prevent accidentally retiring a
    reused username or an account reassigned since the confirmation. The two
    replacement assignments must still match the institution's decision.
    """
    try:
        target = teacher_model.query.filter_by(
            id=64, username='maloji', department='SCSHS',
            class_assigned='9th D', is_active=True)
        if target.count() != 1:
            return 0
        for username, class_name in (('malu', '9th F'), ('sulbha', '9th D')):
            if teacher_model.query.filter_by(
                    username=username, department='SCSHS',
                    class_assigned=class_name, is_active=True).count() != 1:
                raise RuntimeError(
                    'Confirmed replacement teacher assignment changed; '
                    'legacy account was not disabled.')
        changed = target.update(
            {'is_active': False, 'status': 'निष्क्रिय'},
            synchronize_session=False)
        db.session.commit()
        return changed
    except Exception:
        db.session.rollback()
        raise
