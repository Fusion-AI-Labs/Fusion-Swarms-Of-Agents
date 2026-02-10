# Fusion Swarms — Feature Integration Book

**Version:** 1.0  
**Created:** 2026-02-09  
**Status:** IN PROGRESS  

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Architecture Overview](#2-architecture-overview)
3. [Implementation Guide by Feature Group](#3-implementation-guide-by-feature-group)
4. [API Specifications](#4-api-specifications)
5. [Frontend Component Specifications](#5-frontend-component-specifications)
6. [Database Schema Updates](#6-database-schema-updates)
7. [Testing Strategy](#7-testing-strategy)
8. [Deployment Checklist](#8-deployment-checklist)

---

## 1. Executive Summary

This document provides comprehensive implementation details for integrating 100+ features into the Fusion Swarms multi-agent framework. The features span:

- **Video Generation System:** Venice Video Studio with multi-model comparison, transitions, and playback
- **Image Generation:** Enhanced display, recent images, editing improvements
- **Chat & Messaging:** Character insights, reasoning toggle, prompt suggestions
- **API Infrastructure:** Playground, SSE streaming, error handling
- **Mobile App:** Sharing, folder management, responsive design
- **Wallet & Payments:** Credit management, subscription upgrades
- **UI/UX:** Model selection, visual indicators, responsive layouts

---

## 2. Architecture Overview

### 2.1 Backend Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Flask Backend                            │
├─────────────────────────────────────────────────────────────────┤
│  API Layer (python/api/*)                                       │
│  ├── playground_v1.py        - API testing interface            │
│  ├── video_gen_v1.py         - Video generation endpoints       │
│  ├── image_gen_v1.py         - Image generation (existing)      │
│  ├── cortex_data_v1.py       - Cortex entity management         │
│  └── message_async.py        - Enhanced SSE streaming           │
├─────────────────────────────────────────────────────────────────┤
│  Provider Layer (python/providers/*)                            │
│  ├── base.py                 - Base classes with new flags      │
│  ├── venice_adapter.py       - Venice Video Studio support      │
│  ├── fal_adapter.py          - Fal.ai video generation          │
│  └── model_router.py         - Traffic routing                  │
├─────────────────────────────────────────────────────────────────┤
│  Helpers (python/helpers/*)                                     │
│  ├── containers.py           - Container wrapper structs        │
│  ├── video_engine.py         - Video generation engine          │
│  ├── character_insights.py   - Insight extraction               │
│  └── errors.py               - Enhanced error handling          │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Frontend Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Vanilla JS Frontend                         │
├─────────────────────────────────────────────────────────────────┤
│  Stores (webui/components/**/store.js)                          │
│  ├── video-studio-store.js   - Video generation state           │
│  ├── image-gen-store.js      - Image generation (existing)      │
│  └── character-store.js      - Character settings               │
├─────────────────────────────────────────────────────────────────┤
│  Components (webui/components/)                                 │
│  ├── video-studio/           - Video Studio dashboard           │
│  ├── character/              - Character mode components        │
│  └── modals/                 - Enhanced modals                  │
├─────────────────────────────────────────────────────────────────┤
│  Utilities (webui/js/)                                          │
│  ├── video-player.js         - Enhanced video playback          │
│  ├── notifications.js        - Browser notifications            │
│  └── api.js                  - API client enhancements          │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Implementation Guide by Feature Group

### 3.1 Video Generation System

#### 3.1.1 Venice Video Studio Architecture

**Files to Create:**
- `python/api/video_gen_v1.py` - Video generation API endpoints
- `python/helpers/video_engine.py` - Core video generation engine
- `webui/components/video-studio/video-studio-dashboard.html`
- `webui/components/video-studio/video-studio-store.js`

**Key Components:**

```python
# python/helpers/video_engine.py
@dataclass
class VideoGenConfig:
    prompt: str
    model: str
    provider: str
    width: int = 1024
    height: int = 768
    duration: int = 5  # seconds
    start_image: Optional[str] = None  # base64
    end_image: Optional[str] = None    # base64
    audio_enabled: bool = False
    transition_style: str = "smooth"

@dataclass
class VideoModelSchema:
    id: str
    name: str
    provider: str
    supports_end_image: bool = False
    supports_audio: bool = False
    model_sets: List[str] = field(default_factory=list)
    max_duration: int = 10
    default_resolution: Tuple[int, int] = (1024, 768)

class VideoGenerationEngine:
    async def text_to_video(self, config: VideoGenConfig) -> GeneratedVideo
    async def image_to_video(self, config: VideoGenConfig) -> GeneratedVideo
    async def generate_with_transitions(self, config: VideoGenConfig) -> GeneratedVideo
    async def batch_compare(self, configs: List[VideoGenConfig]) -> List[GeneratedVideo]
```

**UI Implementation:**

```html
<!-- webui/components/video-studio/video-studio-dashboard.html -->
<div x-data="{
  activeTab: 'generate',
  selectedModels: [],
  generationQueue: [],
  showComparison: false,
  videoPlayer: null
}">
  <!-- Multi-model selector -->
  <div class="model-comparison-selector">
    <template x-for="model in availableModels" :key="model.id">
      <div class="model-card" 
           :class="{ 'selected': selectedModels.includes(model.id) }"
           @click="toggleModel(model.id)">
        <span class="model-privacy-indicator" x-show="model.isPrivate">
          <svg><!-- privacy icon --></svg>
        </span>
        <span class="audio-indicator" x-show="model.supportsAudio">🔊</span>
      </div>
    </template>
  </div>
  
  <!-- Video queue with thumbnails -->
  <div class="video-queue">
    <template x-for="video in generationQueue" :key="video.id">
      <div class="video-queue-item">
        <img :src="video.thumbnailUrl" class="thumbnail-preview">
        <div x-show="video.status === 'error'" class="error-actions">
          <button @click="retryWithUncensored(video)">Retry Uncensored</button>
          <button @click="deleteVideo(video.id)">Delete</button>
        </div>
      </div>
    </template>
  </div>
  
  <!-- Persistent video player -->
  <div class="video-player-container" x-ref="videoPlayer">
    <video @click="toggleAudio()" 
           @mouseenter="unmute()" 
           @mouseleave="mute()">
    </video>
  </div>
</div>
```

#### 3.1.2 Video Transition Models

```python
# Video transition with start/end frames
async def generate_with_transitions(self, config: VideoGenConfig) -> GeneratedVideo:
    """Generate video with specified start and end frames."""
    
    # Validate model supports transitions
    model_schema = self.get_model_schema(config.model)
    if not model_schema.supports_end_image and config.end_image:
        raise ValueError(f"Model {config.model} does not support end frames")
    
    # Enhance prompt for transitions
    enhanced_prompt = self._enhance_video_prompt(config)
    
    # Call provider API
    if config.provider == "venice":
        return await self._venice_generate_with_frames(config, enhanced_prompt)
    elif config.provider == "fal":
        return await self._fal_generate_with_frames(config, enhanced_prompt)
    
def _enhance_video_prompt(self, config: VideoGenConfig) -> str:
    """Enhance prompt with motion, camera, and audio details."""
    base = config.prompt
    
    # Add motion descriptors
    motions = []
    if "camera" not in base.lower():
        motions.append("smooth camera movement")
    if "motion" not in base.lower():
        motions.append("natural motion")
    
    # Add audio atmosphere if enabled
    if config.audio_enabled:
        motions.append("immersive audio atmosphere")
    
    if motions:
        base += f", {', '.join(motions)}"
    
    return base
```

#### 3.1.3 Browser Notifications

```javascript
// webui/js/notifications.js
class VideoNotificationManager {
  async requestPermission() {
    if ('Notification' in window) {
      const permission = await Notification.requestPermission();
      return permission === 'granted';
    }
    return false;
  }
  
  notifyVideoComplete(video) {
    if (Notification.permission === 'granted') {
      new Notification('Video Generation Complete', {
        body: `Your video "${video.prompt.substring(0, 50)}..." is ready!`,
        icon: '/public/video-complete-icon.png',
        tag: video.id,
        requireInteraction: true
      });
    }
  }
  
  notifyVideoError(video, error) {
    if (Notification.permission === 'granted') {
      new Notification('Video Generation Failed', {
        body: `Error: ${error.message}. Click to retry.`,
        icon: '/public/video-error-icon.png',
        tag: video.id
      });
    }
  }
}
```

---

### 3.2 Image Generation Enhancements

#### 3.2.1 Recent Images Helper

```javascript
// webui/components/image-gen/image-gen-store.js
const recentImagesStore = {
  images: [],
  maxImages: 20,
  
  addImage(image) {
    this.images.unshift({
      ...image,
      addedAt: Date.now()
    });
    if (this.images.length > this.maxImages) {
      this.images.pop();
    }
    this.persist();
  },
  
  getRecentForChat() {
    return this.images.slice(0, 10);
  },
  
  persist() {
    localStorage.setItem('fusion_recent_images', JSON.stringify(this.images));
  }
};
```

#### 3.2.2 Image Placeholders & Progressive Loading

```html
<!-- Progressive image loading -->
<div class="image-container">
  <!-- Skeleton placeholder -->
  <div class="image-skeleton" x-show="!imageLoaded"></div>
  
  <!-- Actual image with fade-in -->
  <img :src="imageUrl" 
       @load="imageLoaded = true"
       :class="{ 'loaded': imageLoaded }"
       class="progressive-image">
       
  <!-- Metadata overlay -->
  <div class="image-metadata" x-show="showInfo">
    <span x-text="image.prompt"></span>
    <span x-text="`${image.width}x${image.height}`"></span>
    <span x-text="image.model"></span>
  </div>
</div>
```

```css
/* Progressive image loading styles */
.image-skeleton {
  background: linear-gradient(90deg, #1a1a1a 25%, #2a2a2a 50%, #1a1a1a 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
}

.progressive-image {
  opacity: 0;
  transition: opacity 0.3s ease;
}

.progressive-image.loaded {
  opacity: 1;
}

@keyframes shimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
```

---

### 3.3 Chat & Character Features

#### 3.3.1 Character Insights Extraction

```python
# python/helpers/character_insights.py
from dataclasses import dataclass
from typing import List, Dict, Optional

@dataclass
class DemographicInfo:
    age: Optional[str] = None
    gender: Optional[str] = None
    ethnicity: Optional[str] = None
    occupation: Optional[str] = None

@dataclass
class PhysicalAppearance:
    height: Optional[str] = None
    build: Optional[str] = None
    hair_color: Optional[str] = None
    eye_color: Optional[str] = None
    distinguishing_features: List[str] = None

@dataclass
class CharacterInsight:
    entity_id: str
    name: str
    demographics: DemographicInfo
    physical: PhysicalAppearance
    personality_traits: List[str]
    backstory: str
    relationships: List[Dict]
    extracted_at: str

class InsightExtractor:
    """Extract character insights from conversations."""
    
    async def extract_from_conversation(
        self, 
        messages: List[Dict]
    ) -> CharacterInsight:
        """Analyze conversation and extract character profile."""
        
        # Use LLM to extract structured information
        extraction_prompt = self._build_extraction_prompt(messages)
        
        response = await self.llm.generate(
            prompt=extraction_prompt,
            response_format={"type": "json_object"}
        )
        
        return self._parse_insight_response(response)
    
    def _build_extraction_prompt(self, messages: List[Dict]) -> str:
        return f"""
        Analyze the following conversation and extract character information.
        Return a JSON object with:
        - name: character name
        - demographics: {{age, gender, ethnicity, occupation}}
        - physical: {{height, build, hair_color, eye_color, distinguishing_features}}
        - personality_traits: list of traits
        - backstory: brief background
        - relationships: list of {{name, relationship_type}}
        
        Conversation:
        {self._format_messages(messages)}
        """
```

#### 3.3.2 Character Mode Toggle

```html
<!-- webui/components/character/character-mode-toggle.html -->
<div class="character-mode-toggle" x-data="{
  isCharacterMode: false,
  reasoningEnabled: false,
  storySuggestionsEnabled: false,
  selectedCharacter: null
}">
  <button @click="isCharacterMode = !isCharacterMode"
          :class="{ 'active': isCharacterMode }"
          class="mode-toggle-btn">
    <span class="material-symbols-outlined">person</span>
    <span>Character Mode</span>
  </button>
  
  <div x-show="isCharacterMode" class="character-settings">
    <!-- Reasoning toggle -->
    <label class="setting-item">
      <input type="checkbox" x-model="reasoningEnabled">
      <span>Reasoning Enabled</span>
    </label>
    
    <!-- Story suggestions toggle -->
    <label class="setting-item">
      <input type="checkbox" x-model="storySuggestionsEnabled">
      <span>Story Suggestions</span>
    </label>
    
    <!-- Character selector -->
    <select x-model="selectedCharacter">
      <option value="">Select Character...</option>
      <template x-for="char in characters" :key="char.id">
        <option :value="char.id" x-text="char.name"></option>
      </template>
    </select>
    
    <!-- Insights tab -->
    <div x-show="selectedCharacter" class="insights-panel">
      <button @click="showInsights = true">View Insights</button>
    </div>
  </div>
</div>
```

---

### 3.4 API Playground

#### 3.4.1 Playground Implementation

```python
# python/api/playground_v1.py
from flask import jsonify, request, Response
import json

class APIPlayground:
    """Interactive API testing interface."""
    
    def register_routes(self, app):
        @app.route('/api/v1/playground/endpoints', methods=['GET'])
        def list_endpoints():
            """List all available API endpoints with documentation."""
            return jsonify({
                'endpoints': [
                    {
                        'path': '/images/v1/generate',
                        'method': 'POST',
                        'description': 'Generate images from text prompt',
                        'parameters': {
                            'prompt': {'type': 'string', 'required': True},
                            'model': {'type': 'string', 'required': False},
                            'width': {'type': 'integer', 'default': 1024},
                            'height': {'type': 'integer', 'default': 1024}
                        },
                        'code_examples': {
                            'curl': 'curl -X POST ...',
                            'python': 'import requests...',
                            'javascript': 'fetch(...)'
                        }
                    },
                    # ... more endpoints
                ]
            })
        
        @app.route('/api/v1/playground/test', methods=['POST'])
        async def test_endpoint():
            """Execute test request and return real-time response."""
            data = request.get_json()
            endpoint = data.get('endpoint')
            params = data.get('params', {})
            
            # Execute request with streaming response
            async def generate_stream():
                yield json.dumps({'status': 'started', 'timestamp': time.time()})
                
                try:
                    result = await self._execute_test(endpoint, params)
                    yield json.dumps({'status': 'complete', 'result': result})
                except Exception as e:
                    yield json.dumps({'status': 'error', 'error': str(e)})
            
            return Response(
                generate_stream(),
                mimetype='application/x-ndjson'
            )
```

#### 3.4.2 Enhanced Error Handling

```python
# python/helpers/errors.py
from enum import Enum
from typing import Dict, Optional

class ErrorCode(Enum):
    # Model errors
    MODEL_RUNNER_REJECTION = "MODEL_RUNNER_REJECTION"
    VALIDATION_FAILURE = "VALIDATION_FAILURE"
    CONTENT_POLICY_VIOLATION = "CONTENTPOLICYVIOLATION"
    
    # Provider errors
    PROVIDER_UNAVAILABLE = "PROVIDER_UNAVAILABLE"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    
    # User errors
    INSUFFICIENT_CREDITS = "INSUFFICIENT_CREDITS"
    AUTHENTICATION_REQUIRED = "AUTHENTICATION_REQUIRED"

class FusionError(Exception):
    """Base error with user-friendly messages."""
    
    def __init__(
        self, 
        code: ErrorCode, 
        message: str,
        user_message: Optional[str] = None,
        details: Optional[Dict] = None
    ):
        self.code = code
        self.message = message
        self.user_message = user_message or self._get_default_user_message(code)
        self.details = details or {}
        super().__init__(message)
    
    def _get_default_user_message(self, code: ErrorCode) -> str:
        messages = {
            ErrorCode.CONTENT_POLICY_VIOLATION: 
                "This request couldn't be processed due to content policy. Please try rephrasing your request.",
            ErrorCode.INSUFFICIENT_CREDITS:
                "You don't have enough credits for this operation. Please purchase more credits.",
            ErrorCode.AUTHENTICATION_REQUIRED:
                "Please log in to use this feature.",
        }
        return messages.get(code, "An unexpected error occurred. Please try again.")
    
    def to_dict(self) -> Dict:
        return {
            'error': {
                'code': self.code.value,
                'message': self.message,
                'user_message': self.user_message,
                'details': self.details
            }
        }
```

---

### 3.5 Wallet & Payments

#### 3.5.1 Credit Management

```python
# python/helpers/credits.py
from dataclasses import dataclass
from typing import Optional

@dataclass
class CreditBalance:
    available: int
    pending: int
    reserved: int
    
    @property
    def total(self) -> int:
        return self.available + self.pending
    
    @property
    def usable(self) -> int:
        return self.available - self.reserved

class CreditManager:
    """Manage user credits across features."""
    
    async def get_balance(self, user_id: str) -> CreditBalance:
        """Get current credit balance."""
        pass
    
    async def reserve_for_operation(
        self, 
        user_id: str, 
        operation_type: str,
        estimated_cost: int
    ) -> bool:
        """Reserve credits for an operation."""
        pass
    
    async def deduct_for_video(
        self,
        user_id: str,
        model: str,
        duration: int,
        resolution: tuple
    ) -> bool:
        """Calculate and deduct credits for video generation."""
        cost = self._calculate_video_cost(model, duration, resolution)
        
        balance = await self.get_balance(user_id)
        if balance.usable < cost:
            raise FusionError(
                ErrorCode.INSUFFICIENT_CREDITS,
                f"Need {cost} credits, have {balance.usable}",
                details={'required': cost, 'available': balance.usable}
            )
        
        await self._deduct(user_id, cost)
        return True
```

#### 3.5.2 Payment UI Components

```html
<!-- Credit display in Video Studio -->
<div class="credit-display" x-data="{ showPurchase: false }">
  <div class="credit-balance" :class="{ 'low': credits < 100 }">
    <span class="material-symbols-outlined">token</span>
    <span x-text="credits">0</span> credits
  </div>
  
  <div x-show="credits < requiredCredits" class="credit-warning">
    <p>Need <span x-text="requiredCredits - credits"></span> more credits</p>
    <button @click="showPurchase = true" class="btn-purchase">
      Purchase Credits
    </button>
  </div>
  
  <!-- Disabled submit explanation -->
  <div x-show="!isLoggedIn" class="login-required">
    <p>Please log in to use credit-billed models</p>
    <button @click="showLogin()">Log In</button>
  </div>
</div>
```

---

## 4. API Specifications

### 4.1 Video Generation Endpoints

```yaml
POST /api/v1/videos/generate:
  summary: Generate a video from text or image
  requestBody:
    content:
      application/json:
        schema:
          type: object
          properties:
            prompt:
              type: string
              required: true
            model:
              type: string
              default: "vidu-1.0"
            width:
              type: integer
              default: 1024
            height:
              type: integer
              default: 768
            duration:
              type: integer
              default: 5
            start_image:
              type: string
              description: Base64 encoded start frame
            end_image:
              type: string
              description: Base64 encoded end frame
            audio_enabled:
              type: boolean
              default: false
  responses:
    200:
      description: Video generation started
      content:
        application/json:
          schema:
            type: object
            properties:
              job_id:
                type: string
              status:
                type: string
                enum: [queued, processing, completed, failed]
              estimated_time:
                type: integer

GET /api/v1/videos/{job_id}:
  summary: Get video generation status and result
  responses:
    200:
      content:
        application/json:
          schema:
            type: object
            properties:
              job_id:
                type: string
              status:
                type: string
              video_url:
                type: string
              thumbnail_url:
                type: string
              generation_time_ms:
                type: integer

POST /api/v1/videos/compare:
  summary: Generate videos with multiple models for comparison
  requestBody:
    content:
      application/json:
        schema:
          type: object
          properties:
            prompt:
              type: string
            models:
              type: array
              items:
                type: string
```

### 4.2 Character Insights Endpoints

```yaml
POST /api/v1/characters/extract:
  summary: Extract character insights from conversation
  requestBody:
    content:
      application/json:
        schema:
          type: object
          properties:
            conversation_id:
              type: string
            messages:
              type: array
  responses:
    200:
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/CharacterInsight'

GET /api/v1/characters/{character_id}/insights:
  summary: Get cached insights for a character
  responses:
    200:
      content:
        application/json:
          schema:
            type: object
            properties:
              demographics:
                $ref: '#/components/schemas/DemographicInfo'
              physical:
                $ref: '#/components/schemas/PhysicalAppearance'
              personality_traits:
                type: array
                items:
                  type: string
```

---

## 5. Frontend Component Specifications

### 5.1 Video Studio Store

```javascript
// webui/components/video-studio/video-studio-store.js
export const store = {
  // State
  availableModels: [],
  selectedModels: [],
  generationQueue: [],
  completedVideos: [],
  activePlayer: null,
  
  // Settings
  defaultDuration: 5,
  defaultResolution: '1024x768',
  audioEnabled: false,
  
  // Actions
  async init() {
    this.availableModels = await this.fetchVideoModels();
    this.loadPersistedState();
  },
  
  async fetchVideoModels() {
    const response = await fetch('/api/v1/videos/models');
    return await response.json();
  },
  
  toggleModel(modelId) {
    const index = this.selectedModels.indexOf(modelId);
    if (index > -1) {
      this.selectedModels.splice(index, 1);
    } else {
      // Limit to 4 models for comparison
      if (this.selectedModels.length < 4) {
        this.selectedModels.push(modelId);
      }
    }
  },
  
  async generateVideo(config) {
    const job = {
      id: generateId(),
      config,
      status: 'queued',
      progress: 0,
      thumbnailUrl: null,
      resultUrl: null
    };
    
    this.generationQueue.push(job);
    
    // Start generation
    const response = await fetch('/api/v1/videos/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(config)
    });
    
    const result = await response.json();
    job.jobId = result.job_id;
    
    // Poll for completion
    this.pollJobStatus(job);
    
    return job;
  },
  
  async pollJobStatus(job) {
    while (job.status !== 'completed' && job.status !== 'failed') {
      await sleep(2000);
      
      const response = await fetch(`/api/v1/videos/${job.jobId}`);
      const status = await response.json();
      
      job.status = status.status;
      job.progress = status.progress;
      
      if (status.thumbnail_url) {
        job.thumbnailUrl = status.thumbnail_url;
      }
      
      if (status.status === 'completed') {
        job.resultUrl = status.video_url;
        job.generationTime = status.generation_time_ms;
        this.completedVideos.push(job);
        
        // Show notification
        videoNotificationManager.notifyVideoComplete(job);
      } else if (status.status === 'failed') {
        job.error = status.error;
        videoNotificationManager.notifyVideoError(job, status.error);
      }
    }
  },
  
  async retryWithUncensored(job) {
    const uncensoredModel = this.findUncensoredVariant(job.config.model);
    if (uncensoredModel) {
      job.config.model = uncensoredModel;
      job.status = 'queued';
      job.error = null;
      await this.generateVideo(job.config);
    }
  },
  
  deleteVideo(jobId) {
    const index = this.generationQueue.findIndex(j => j.id === jobId);
    if (index > -1) {
      this.generationQueue.splice(index, 1);
    }
  },
  
  // Persistence
  persistState() {
    localStorage.setItem('video_studio_state', JSON.stringify({
      selectedModels: this.selectedModels,
      completedVideos: this.completedVideos,
      defaultDuration: this.defaultDuration,
      defaultResolution: this.defaultResolution
    }));
  },
  
  loadPersistedState() {
    const saved = localStorage.getItem('video_studio_state');
    if (saved) {
      const state = JSON.parse(saved);
      this.selectedModels = state.selectedModels || [];
      this.completedVideos = state.completedVideos || [];
      this.defaultDuration = state.defaultDuration || 5;
      this.defaultResolution = state.defaultResolution || '1024x768';
    }
  }
};
```

---

## 6. Database Schema Updates

### 6.1 Video Generation Table

```sql
-- Video generation jobs
CREATE TABLE video_generations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    job_id VARCHAR(255) UNIQUE NOT NULL,
    prompt TEXT NOT NULL,
    model VARCHAR(100) NOT NULL,
    provider VARCHAR(50) NOT NULL,
    width INTEGER DEFAULT 1024,
    height INTEGER DEFAULT 768,
    duration INTEGER DEFAULT 5,
    start_image_url TEXT,
    end_image_url TEXT,
    audio_enabled BOOLEAN DEFAULT FALSE,
    status VARCHAR(50) DEFAULT 'queued',
    progress INTEGER DEFAULT 0,
    result_url TEXT,
    thumbnail_url TEXT,
    generation_time_ms INTEGER,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP
);

-- Video generation model sets
CREATE TABLE video_model_sets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    description TEXT,
    category VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Model to set relationship
CREATE TABLE video_model_set_members (
    model_id UUID REFERENCES video_models(id),
    set_id UUID REFERENCES video_model_sets(id),
    PRIMARY KEY (model_id, set_id)
);
```

### 6.2 Character Insights Table

```sql
-- Character insights
CREATE TABLE character_insights (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_id VARCHAR(255) UNIQUE NOT NULL,
    user_id UUID REFERENCES users(id),
    name VARCHAR(255),
    age VARCHAR(50),
    gender VARCHAR(50),
    ethnicity VARCHAR(100),
    occupation VARCHAR(255),
    height VARCHAR(50),
    build VARCHAR(50),
    hair_color VARCHAR(100),
    eye_color VARCHAR(100),
    distinguishing_features JSONB,
    personality_traits JSONB,
    backstory TEXT,
    relationships JSONB,
    extracted_from UUID REFERENCES conversations(id),
    extracted_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Index for quick lookup
CREATE INDEX idx_character_insights_user ON character_insights(user_id);
CREATE INDEX idx_character_insights_entity ON character_insights(entity_id);
```

---

## 7. Testing Strategy

### 7.1 Unit Tests

```python
# tests/test_video_generation.py
import pytest
from python.helpers.video_engine import VideoGenerationEngine, VideoGenConfig

@pytest.fixture
def video_engine():
    return VideoGenerationEngine()

@pytest.fixture
def sample_config():
    return VideoGenConfig(
        prompt="A serene mountain landscape",
        model="vidu-1.0",
        provider="venice",
        width=1024,
        height=768,
        duration=5
    )

async def test_text_to_video(video_engine, sample_config):
    result = await video_engine.text_to_video(sample_config)
    assert result.id is not None
    assert result.status in ['queued', 'processing', 'completed']

async def test_video_with_transitions(video_engine):
    config = VideoGenConfig(
        prompt="Character walking through a forest",
        model="vidu-transition",
        start_image="base64_encoded_start...",
        end_image="base64_encoded_end..."
    )
    result = await video_engine.generate_with_transitions(config)
    assert result.has_transitions is True

async def test_batch_comparison(video_engine):
    configs = [
        VideoGenConfig(prompt="Test 1", model="model-a"),
        VideoGenConfig(prompt="Test 1", model="model-b"),
        VideoGenConfig(prompt="Test 1", model="model-c"),
    ]
    results = await video_engine.batch_compare(configs)
    assert len(results) == 3
```

### 7.2 Integration Tests

```python
# tests/integration/test_video_studio.py
@pytest.mark.integration
async def test_full_video_generation_flow(client):
    # 1. Request video generation
    response = await client.post('/api/v1/videos/generate', json={
        'prompt': 'A robot dancing',
        'model': 'vidu-1.0',
        'duration': 5
    })
    assert response.status_code == 200
    data = await response.get_json()
    job_id = data['job_id']
    
    # 2. Poll for completion
    max_attempts = 30
    for _ in range(max_attempts):
        status_resp = await client.get(f'/api/v1/videos/{job_id}')
        status = await status_resp.get_json()
        if status['status'] == 'completed':
            break
        await asyncio.sleep(1)
    
    assert status['status'] == 'completed'
    assert status['video_url'] is not None
    assert status['generation_time_ms'] > 0
```

---

## 8. Deployment Checklist

### Pre-Deployment
- [ ] All unit tests passing
- [ ] Integration tests passing
- [ ] Database migrations tested
- [ ] API documentation updated
- [ ] Feature flags configured

### Deployment Steps
1. Run database migrations
2. Deploy backend changes
3. Deploy frontend assets
4. Update provider configurations
5. Enable feature flags gradually

### Post-Deployment
- [ ] Monitor error rates
- [ ] Check video generation success rate
- [ ] Verify credit deduction accuracy
- [ ] Monitor API response times
- [ ] Collect user feedback

---

*Document Version 1.0 - Feature Integration Book*
