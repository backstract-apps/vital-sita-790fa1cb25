from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AppSettings(BaseModel):
    user_id: int
    polling_interval_seconds: int
    notifications_enabled: int
    trading_hours_only: int
    theme: str
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadAppSettings(BaseModel):
    user_id: int
    polling_interval_seconds: int
    notifications_enabled: int
    trading_hours_only: int
    theme: str
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class PriceAlerts(BaseModel):
    watchlist_entry_id: int
    target_price: float
    direction: str
    is_active: int
    triggered_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadPriceAlerts(BaseModel):
    watchlist_entry_id: int
    target_price: float
    direction: str
    is_active: int
    triggered_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class WatchlistEntries(BaseModel):
    user_id: int
    symbol: str
    company_name: Optional[str]=None
    last_price: Optional[float]=None
    last_change: Optional[float]=None
    last_change_percent: Optional[float]=None
    last_updated_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadWatchlistEntries(BaseModel):
    user_id: int
    symbol: str
    company_name: Optional[str]=None
    last_price: Optional[float]=None
    last_change: Optional[float]=None
    last_change_percent: Optional[float]=None
    last_updated_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPriceAlerts(BaseModel):
    watchlist_entry_id: int = Field(...)
    target_price: Any = Field(...)
    direction: str = Field(..., max_length=10)
    is_active: int = Field(...)
    triggered_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutPriceAlertsId(BaseModel):
    id: str = Field(..., max_length=100)
    watchlist_entry_id: int = Field(...)
    target_price: Any = Field(...)
    direction: str = Field(..., max_length=10)
    is_active: int = Field(...)
    triggered_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostWatchlistEntries(BaseModel):
    user_id: int = Field(...)
    symbol: str = Field(..., max_length=20)
    company_name: Optional[str]=None
    last_price: Optional[Any]=None
    last_change: Optional[Any]=None
    last_change_percent: Optional[Any]=None
    last_updated_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutWatchlistEntriesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: int = Field(...)
    symbol: str = Field(..., max_length=20)
    company_name: Optional[str]=None
    last_price: Optional[Any]=None
    last_change: Optional[Any]=None
    last_change_percent: Optional[Any]=None
    last_updated_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAppSettings(BaseModel):
    user_id: Union[int, float] = Field(...)
    polling_interval_seconds: Union[int, float] = Field(...)
    notifications_enabled: Union[int, float] = Field(...)
    trading_hours_only: Union[int, float] = Field(...)
    theme: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAppSettingsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    polling_interval_seconds: Union[int, float] = Field(...)
    notifications_enabled: Union[int, float] = Field(...)
    trading_hours_only: Union[int, float] = Field(...)
    theme: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetPriceAlertsIdQueryParams(BaseModel):
    """Query parameter validation for get_price_alerts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeletePriceAlertsIdQueryParams(BaseModel):
    """Query parameter validation for delete_price_alerts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetWatchlistEntriesIdQueryParams(BaseModel):
    """Query parameter validation for get_watchlist_entries_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteWatchlistEntriesIdQueryParams(BaseModel):
    """Query parameter validation for delete_watchlist_entries_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAppSettingsIdQueryParams(BaseModel):
    """Query parameter validation for get_app_settings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAppSettingsIdQueryParams(BaseModel):
    """Query parameter validation for delete_app_settings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
