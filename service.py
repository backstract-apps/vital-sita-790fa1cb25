from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_price_alerts(
    request: Request,
    db: Session,
):

    query = db.query(models.PriceAlerts)

    price_alerts_all = query.all()
    price_alerts_all = (
        [new_data.to_dict() for new_data in price_alerts_all]
        if price_alerts_all
        else price_alerts_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"price_alerts_all": price_alerts_all},
    }
    return res


async def get_price_alerts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PriceAlerts)
    query = query.filter(and_(models.PriceAlerts.id == id))

    price_alerts_one = query.first()

    price_alerts_one = (
        (
            price_alerts_one.to_dict()
            if hasattr(price_alerts_one, "to_dict")
            else vars(price_alerts_one)
        )
        if price_alerts_one
        else price_alerts_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"price_alerts_one": price_alerts_one},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """Q0USPksKMe_jSo-Hl-U-8FnO6XQO0SpykWxVfkVHngk="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """Q0USPksKMe_jSo-Hl-U-8FnO6XQO0SpykWxVfkVHngk="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_watchlist_entries(
    request: Request,
    db: Session,
):

    query = db.query(models.WatchlistEntries)

    watchlist_entries_all = query.all()
    watchlist_entries_all = (
        [new_data.to_dict() for new_data in watchlist_entries_all]
        if watchlist_entries_all
        else watchlist_entries_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"watchlist_entries_all": watchlist_entries_all},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJzYWhzYW5qaXYxMTFAZ21haWwuY29tIiwgInVzZXJfaWQiOiAiMGFmYWQ2ZGEzMWE1NDIxYmIzNGVlYzMzYWNkYTg1YjEiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjExNCIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiU2Fuaml2IHNoYWgiLCAic2lnbnVwX3F1ZXN0aW9uIjogMCwgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODE5NzA1MTMsICJleHBpcnlfdGltZSI6IDE3ODE5NzA1MTN9igwbKrsHAQfUiRWBmBuIiQL7nDp6X9ohqL-w7hRkZcyAZFpPu5woVVGmywkwa8NEZ5ouxB4lpZWTZhteYzXxCg",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_d40c90b35af946a3b49cf16978b02e85",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_price_alerts(
    request: Request,
    db: Session,
    raw_data: schemas.PostPriceAlerts,
):
    watchlist_entry_id: Union[int, float] = raw_data.watchlist_entry_id
    target_price: float = raw_data.target_price
    direction: str = raw_data.direction
    is_active: Union[int, float] = raw_data.is_active
    triggered_at_dt: str = convert_to_datetime(raw_data.triggered_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "direction": direction,
        "is_active": is_active,
        "target_price": target_price,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "triggered_at_dt": triggered_at_dt,
        "watchlist_entry_id": watchlist_entry_id,
    }
    new_price_alerts = models.PriceAlerts(**record_to_be_added)
    db.add(new_price_alerts)
    db.commit()
    db.refresh(new_price_alerts)
    price_alerts_inserted_record = new_price_alerts.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"price_alerts_inserted_record": price_alerts_inserted_record},
    }
    return res


async def put_price_alerts_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutPriceAlertsId,
):
    id: str = raw_data.id
    watchlist_entry_id: Union[int, float] = raw_data.watchlist_entry_id
    target_price: float = raw_data.target_price
    direction: str = raw_data.direction
    is_active: Union[int, float] = raw_data.is_active
    triggered_at_dt: str = convert_to_datetime(raw_data.triggered_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.PriceAlerts)
    query = query.filter(and_(models.PriceAlerts.id == id))
    price_alerts_edited_record = query.first()

    if price_alerts_edited_record:
        for key, value in {
            "id": id,
            "direction": direction,
            "is_active": is_active,
            "target_price": target_price,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "triggered_at_dt": triggered_at_dt,
            "watchlist_entry_id": watchlist_entry_id,
        }.items():
            setattr(price_alerts_edited_record, key, value)

        db.commit()

        db.refresh(price_alerts_edited_record)

        price_alerts_edited_record = (
            price_alerts_edited_record.to_dict()
            if hasattr(price_alerts_edited_record, "to_dict")
            else vars(price_alerts_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"price_alerts_edited_record": price_alerts_edited_record},
    }
    return res


async def delete_price_alerts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PriceAlerts)
    query = query.filter(and_(models.PriceAlerts.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        price_alerts_deleted = record_to_delete.to_dict()
    else:
        price_alerts_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"price_alerts_deleted": price_alerts_deleted},
    }
    return res


async def get_watchlist_entries_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WatchlistEntries)
    query = query.filter(and_(models.WatchlistEntries.id == id))

    watchlist_entries_one = query.first()

    watchlist_entries_one = (
        (
            watchlist_entries_one.to_dict()
            if hasattr(watchlist_entries_one, "to_dict")
            else vars(watchlist_entries_one)
        )
        if watchlist_entries_one
        else watchlist_entries_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"watchlist_entries_one": watchlist_entries_one},
    }
    return res


async def post_watchlist_entries(
    request: Request,
    db: Session,
    raw_data: schemas.PostWatchlistEntries,
):
    user_id: Union[int, float] = raw_data.user_id
    symbol: str = raw_data.symbol
    company_name: str = raw_data.company_name
    last_price: float = raw_data.last_price
    last_change: float = raw_data.last_change
    last_change_percent: float = raw_data.last_change_percent
    last_updated_dt: str = convert_to_datetime(raw_data.last_updated_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "symbol": symbol,
        "user_id": user_id,
        "last_price": last_price,
        "last_change": last_change,
        "company_name": company_name,
        "created_at_dt": created_at_dt,
        "last_updated_dt": last_updated_dt,
        "last_change_percent": last_change_percent,
    }
    new_watchlist_entries = models.WatchlistEntries(**record_to_be_added)
    db.add(new_watchlist_entries)
    db.commit()
    db.refresh(new_watchlist_entries)
    watchlist_entries_inserted_record = new_watchlist_entries.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "watchlist_entries_inserted_record": watchlist_entries_inserted_record
        },
    }
    return res


async def put_watchlist_entries_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutWatchlistEntriesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    symbol: str = raw_data.symbol
    company_name: str = raw_data.company_name
    last_price: float = raw_data.last_price
    last_change: float = raw_data.last_change
    last_change_percent: float = raw_data.last_change_percent
    last_updated_dt: str = convert_to_datetime(raw_data.last_updated_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.WatchlistEntries)
    query = query.filter(and_(models.WatchlistEntries.id == id))
    watchlist_entries_edited_record = query.first()

    if watchlist_entries_edited_record:
        for key, value in {
            "id": id,
            "symbol": symbol,
            "user_id": user_id,
            "last_price": last_price,
            "last_change": last_change,
            "company_name": company_name,
            "created_at_dt": created_at_dt,
            "last_updated_dt": last_updated_dt,
            "last_change_percent": last_change_percent,
        }.items():
            setattr(watchlist_entries_edited_record, key, value)

        db.commit()

        db.refresh(watchlist_entries_edited_record)

        watchlist_entries_edited_record = (
            watchlist_entries_edited_record.to_dict()
            if hasattr(watchlist_entries_edited_record, "to_dict")
            else vars(watchlist_entries_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"watchlist_entries_edited_record": watchlist_entries_edited_record},
    }
    return res


async def delete_watchlist_entries_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WatchlistEntries)
    query = query.filter(and_(models.WatchlistEntries.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        watchlist_entries_deleted = record_to_delete.to_dict()
    else:
        watchlist_entries_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"watchlist_entries_deleted": watchlist_entries_deleted},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def get_app_settings(
    request: Request,
    db: Session,
):

    query = db.query(models.AppSettings)

    app_settings_all = query.all()
    app_settings_all = (
        [new_data.to_dict() for new_data in app_settings_all]
        if app_settings_all
        else app_settings_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"app_settings_all": app_settings_all},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def get_app_settings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AppSettings)
    query = query.filter(and_(models.AppSettings.id == id))

    app_settings_one = query.first()

    app_settings_one = (
        (
            app_settings_one.to_dict()
            if hasattr(app_settings_one, "to_dict")
            else vars(app_settings_one)
        )
        if app_settings_one
        else app_settings_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"app_settings_one": app_settings_one},
    }
    return res


async def post_app_settings(
    request: Request,
    db: Session,
    raw_data: schemas.PostAppSettings,
):
    user_id: Union[int, float] = raw_data.user_id
    polling_interval_seconds: Union[int, float] = raw_data.polling_interval_seconds
    notifications_enabled: Union[int, float] = raw_data.notifications_enabled
    trading_hours_only: Union[int, float] = raw_data.trading_hours_only
    theme: str = raw_data.theme
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "theme": theme,
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "trading_hours_only": trading_hours_only,
        "notifications_enabled": notifications_enabled,
        "polling_interval_seconds": polling_interval_seconds,
    }
    new_app_settings = models.AppSettings(**record_to_be_added)
    db.add(new_app_settings)
    db.commit()
    db.refresh(new_app_settings)
    app_settings_inserted_record = new_app_settings.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"app_settings_inserted_record": app_settings_inserted_record},
    }
    return res


async def put_app_settings_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAppSettingsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    polling_interval_seconds: Union[int, float] = raw_data.polling_interval_seconds
    notifications_enabled: Union[int, float] = raw_data.notifications_enabled
    trading_hours_only: Union[int, float] = raw_data.trading_hours_only
    theme: str = raw_data.theme
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.AppSettings)
    query = query.filter(and_(models.AppSettings.id == id))
    app_settings_edited_record = query.first()

    if app_settings_edited_record:
        for key, value in {
            "id": id,
            "theme": theme,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "trading_hours_only": trading_hours_only,
            "notifications_enabled": notifications_enabled,
            "polling_interval_seconds": polling_interval_seconds,
        }.items():
            setattr(app_settings_edited_record, key, value)

        db.commit()

        db.refresh(app_settings_edited_record)

        app_settings_edited_record = (
            app_settings_edited_record.to_dict()
            if hasattr(app_settings_edited_record, "to_dict")
            else vars(app_settings_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"app_settings_edited_record": app_settings_edited_record},
    }
    return res


async def delete_app_settings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AppSettings)
    query = query.filter(and_(models.AppSettings.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        app_settings_deleted = record_to_delete.to_dict()
    else:
        app_settings_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"app_settings_deleted": app_settings_deleted},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """Q0USPksKMe_jSo-Hl-U-8FnO6XQO0SpykWxVfkVHngk=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
