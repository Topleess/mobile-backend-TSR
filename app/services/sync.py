from datetime import datetime, timezone
from typing import Any, Dict, Optional, List
from uuid import UUID
import logging

from app.models import (
    TSRItem,
    AnalysisTemplate, Reminder, Document
)

# Словарь моделей
SYNC_MODELS = {
    "tsr_items": TSRItem,
}

class SyncService:
    @staticmethod
    async def pull_changes(user_id: UUID, last_pulled_at: Optional[datetime] = None) -> Dict[str, Any]:
        changes = {}
        timestamp = datetime.now(timezone.utc)
        
        logging.info(f"--- PULL CHANGES START ---")
        logging.info(f"User ID: {user_id}")
        logging.info(f"Last Pulled At: {last_pulled_at}")

        # Только tsr_items
        table_name = "tsr_items"
        res_created, res_updated, res_deleted = [], [], []
        
        model = TSRItem
        try:
            # Проверяем связь с БД
            _ = model._meta.db
            
            # Фильтруем по user_id
            query = model.filter(user_id=user_id)
            total_count = await query.count()
            logging.info(f"Table {table_name}: Total records for user: {total_count}")

            if last_pulled_at:
                query = query.filter(updated_at__gt=last_pulled_at)
            
            # ПОЛУЧАЕМ ДАННЫЕ (список объектов)
            records = await query.all()
            logging.info(f"Table {table_name}: Records matching query: {len(records)}")
            
            for record in records:
                record_dict = await SyncService._serialize_record(record)
                if hasattr(record, 'deleted_at') and record.deleted_at is not None:
                    res_deleted.append(str(record_dict["id"]))
                elif last_pulled_at is None or record.created_at > last_pulled_at:
                    res_created.append(record_dict)
                else:
                    res_updated.append(record_dict)
        except Exception as e:
            logging.error(f"Таблица {table_name} ошибка: {e}")
        
        logging.info(f"Table {table_name} -> Created: {len(res_created)}, Updated: {len(res_updated)}, Deleted: {len(res_deleted)}")

        # В словарь ПОПАДАЮТ ТОЛЬКО СПИСКИ, созданные выше
        changes[table_name] = {
            "created": res_created,
            "updated": res_updated,
            "deleted": res_deleted
        }

        # Для остальных таблиц отправляем пустые списки, чтобы клиент не падал
        for empty_table in ["analysis_templates", "reminders", "documents"]:
             changes[empty_table] = {"created": [], "updated": [], "deleted": []}

        logging.info(f"--- PULL CHANGES END ---")

        return {
            "changes": changes,
            "timestamp": int(timestamp.timestamp() * 1000)
        }

    @staticmethod
    async def push_changes(user_id: UUID, changes: Dict[str, Any]) -> None:
        logging.info(f"--- PUSH CHANGES START ---")
        logging.info(f"User ID: {user_id}")
        
        for table_name, table_changes in changes.items():
            model = SYNC_MODELS.get(table_name)
            # Игнорируем лишние таблицы
            if not model: 
                continue
            
            try:
                _ = model._meta.db
                
                # Принудительно ставим user_id
                for record_data in table_changes.get("created", []):
                    record_data["user_id"] = user_id
                    # Чистим старый family_id если он пришел
                    if "family_id" in record_data: del record_data["family_id"]
                    await SyncService._create_or_update_record(model, record_data)
                
                for record_data in table_changes.get("updated", []):
                    record_data["user_id"] = user_id
                    if "family_id" in record_data: del record_data["family_id"]
                    await SyncService._create_or_update_record(model, record_data)
                
                for record_id in table_changes.get("deleted", []):
                    await SyncService._soft_delete_record(model, record_id, user_id)
            except Exception as e: 
                logging.error(f"Push error for {table_name}: {e}")
                logging.error(f"Failed record data: {table_changes}")
                continue
        
        logging.info(f"--- PUSH CHANGES END ---")

    @staticmethod
    async def _serialize_record(record: Any) -> Dict[str, Any]:
        data = {}
        for field_name in record._meta.fields_map.keys():
            if field_name == "user":
                continue
            value = getattr(record, field_name, None)
            if isinstance(value, datetime):
                data[field_name] = int(value.timestamp() * 1000)
            elif isinstance(value, UUID):
                data[field_name] = str(value)
            else:
                data[field_name] = value
        return data

    @staticmethod
    async def _create_or_update_record(model: Any, data: Dict[str, Any]) -> None:
        record_id = data.get("id")
        
        valid_data = {}
        model_fields = model._meta.fields_map.keys()
        
        for key, value in data.items():
            if key in ["_status", "_changed"]:
                continue
            if key in model_fields:
                valid_data[key] = value
        
        for field in ["created_at", "updated_at", "deleted_at", "date", "remind_at", "purchase_date"]:
            if field in valid_data:
                val = valid_data[field]
                if isinstance(val, int):
                    valid_data[field] = datetime.fromtimestamp(val / 1000, tz=timezone.utc)

        if "user_id" in data:
            valid_data["user_id"] = data["user_id"]

        existing = await model.filter(id=record_id).first()
        if existing:
            # Exclude ID from update payload as PK cannot be updated
            update_data = valid_data.copy()
            if "id" in update_data:
                del update_data["id"]
            await model.filter(id=record_id).update(**update_data)
        else:
            await model.create(**valid_data)

    @staticmethod
    async def _soft_delete_record(model: Any, record_id: str, user_id: UUID) -> None:
        try:
            # Force update 'updated_at' so clients picking up 'changes' see the deletion
            count = await model.filter(id=record_id, user_id=user_id).update(
                deleted_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            logging.info(f"Soft delete {model.__name__} ID {record_id}: Updated {count} rows")
        except Exception as e:
            logging.error(f"Soft delete failed for {record_id}: {e}")
