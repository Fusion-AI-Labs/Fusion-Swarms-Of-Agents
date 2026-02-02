#!/usr/bin/env python3
"""GOD Model Integrated Tools"""
import re, json, hashlib
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field

# Model Providers
@dataclass
class ModelProvider:
    name: str
    api_base: str
    api_key_env: str
    models: List[str] = field(default_factory=list)

class ModelProviderManager:
    PROVIDERS = {
        'openai': ModelProvider('OpenAI', 'https://api.openai.com/v1', 'OPENAI_API_KEY', ['gpt-4', 'gpt-3.5-turbo']),
        'anthropic': ModelProvider('Anthropic', 'https://api.anthropic.com', 'ANTHROPIC_API_KEY', ['claude-3-opus', 'claude-3-sonnet'])
    }
    @classmethod
    def get(cls, name): return cls.PROVIDERS.get(name.lower())
    @classmethod
    def list(cls): return list(cls.PROVIDERS.keys())

# API Testing
class APIConnectionTester:
    @staticmethod
    def test(provider, api_key):
        import os, requests
        try:
            if provider == 'openai':
                r = requests.get('https://api.openai.com/v1/models', headers={'Authorization': f'Bearer {api_key}'}, timeout=10)
                return {'success': r.status_code == 200, 'status': r.status_code}
            elif provider == 'anthropic':
                r = requests.get('https://api.anthropic.com/v1/models', headers={'x-api-key': api_key}, timeout=10)
                return {'success': r.status_code == 200, 'status': r.status_code}
        except Exception as e:
            return {'success': False, 'error': str(e)}
        return {'success': False}

# Validation
class ValidationHelpers:
    @staticmethod
    def is_email(email): return bool(re.match(r'^[^@]+@[^@]+\.[^@]+$', email))
    @staticmethod
    def is_url(url): return bool(re.match(r'^https?://', url))
    @staticmethod
    def is_api_key(key, provider='openai'):
        if provider == 'openai': return key.startswith('sk-') and len(key) > 20
        return len(key) > 10

# Settings
@dataclass
class SettingField:
    name: str; type: str; label: str; default: Any = None
    required: bool = False; options: List[str] = field(default_factory=list)

class SettingsManager:
    SCHEMA = {
        'api_provider': SettingField('api_provider', 'select', 'AI Provider', 'openai', True, ['openai', 'anthropic']),
        'api_key': SettingField('api_key', 'string', 'API Key', '', True),
        'model': SettingField('model', 'select', 'Model', 'gpt-4', True, ['gpt-4', 'gpt-3.5-turbo']),
        'temperature': SettingField('temperature', 'number', 'Temperature', 0.7),
        'max_tokens': SettingField('max_tokens', 'number', 'Max Tokens', 2000)
    }
    def __init__(self): self._settings = {k: v.default for k, v in self.SCHEMA.items()}
    def get(self, name): return self._settings.get(name)
    def set(self, name, value):
        if name in self.SCHEMA:
            self._settings[name] = value
            return {'success': True}
        return {'success': False, 'error': 'Unknown setting'}
    def to_dict(self): return self._settings.copy()

# API Key Testing
class APIKeyTester:
    @staticmethod
    def mask(key): return key[:4] + '****' + key[-4:] if len(key) > 8 else '****'
    @staticmethod
    def hash(key): return hashlib.sha256(key.encode()).hexdigest()[:16]
    @classmethod
    def test(cls, provider, key):
        valid_fmt = ValidationHelpers.is_api_key(key, provider)
        if not valid_fmt: return {'success': False, 'format_valid': False}
        conn = APIConnectionTester.test(provider, key)
        return {'success': conn.get('success'), 'format_valid': True, 'masked': cls.mask(key)}

# Globals
_settings = None
def get_settings():
    global _settings
    if _settings is None: _settings = SettingsManager()
    return _settings

__all__ = ['ModelProviderManager', 'APIConnectionTester', 'ValidationHelpers', 'SettingsManager', 'APIKeyTester', 'get_settings']
