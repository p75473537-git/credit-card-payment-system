class DatabaseRouter:
    """Database router for handling different apps"""

    def db_for_read(self, model, **hints):
        """Send read operations to appropriate database"""
        if model._meta.app_label == 'transactions':
            return 'default'
        return 'default'

    def db_for_write(self, model, **hints):
        """Send write operations to appropriate database"""
        return 'default'

    def allow_relation(self, obj1, obj2, **hints):
        """Allow relations between objects"""
        return True

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """Allow migrations on default database"""
        return db == 'default'