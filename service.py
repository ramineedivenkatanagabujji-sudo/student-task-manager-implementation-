"""Application/business logic; validates user input before persistence."""
from datetime import date

class ValidationError(ValueError):
    pass

class TaskService:
    def __init__(self, repository):
        self.repository = repository

    def list(self):
        return self.repository.list()

    def create(self, data):
        if not isinstance(data, dict):
            raise ValidationError('Expected a JSON object.')
        title = data.get('title')
        due_date = data.get('due_date')
        priority = data.get('priority')
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 100:
            raise ValidationError('Title must contain 1–100 characters.')
        try:
            if not isinstance(due_date, str) or date.fromisoformat(due_date).isoformat() != due_date:
                raise ValueError()
        except ValueError:
            raise ValidationError('Enter a valid date in YYYY-MM-DD format.') from None
        if priority not in ('Low', 'Medium', 'High'):
            raise ValidationError('Priority must be Low, Medium or High.')
        return self.repository.create(title.strip(), due_date, priority)

    def set_completed(self, task_id, data):
        if not isinstance(data, dict) or not isinstance(data.get('completed'), bool):
            raise ValidationError('completed must be true or false.')
        return self.repository.set_completed(task_id, data['completed'])

    def delete(self, task_id):
        return self.repository.delete(task_id)
