"""Metrics collection and tracking service"""

import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict, field
from collections import deque
import json

@dataclass
class InferenceMetric:
    """Single inference performance measurement"""
    timestamp: datetime
    latency_ms: float
    fps: float
    detections_count: int
    confidence_scores: List[float] = field(default_factory=list)
    
    def to_dict(self):
        return {
            "timestamp": self.timestamp.isoformat(),
            "latency_ms": round(self.latency_ms, 2),
            "fps": round(self.fps, 2),
            "detections_count": self.detections_count,
            "avg_confidence": round(sum(self.confidence_scores) / len(self.confidence_scores), 3) if self.confidence_scores else 0
        }

@dataclass
class DetectionMetric:
    """Detection accuracy and persistence tracking"""
    timestamp: datetime
    weapon_detected: bool
    weapon_type: Optional[str]
    confidence: float
    persisted: bool
    alert_latency_ms: float = 0.0
    false_positive: bool = False
    false_negative: bool = False
    
    def to_dict(self):
        return {
            "timestamp": self.timestamp.isoformat(),
            "weapon_detected": self.weapon_detected,
            "weapon_type": self.weapon_type,
            "confidence": round(self.confidence, 3),
            "persisted": self.persisted,
            "alert_latency_ms": round(self.alert_latency_ms, 2),
            "false_positive": self.false_positive,
            "false_negative": self.false_negative
        }

class MetricsService:
    """Centralized metrics collection service (singleton)"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MetricsService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, max_history: int = 1000):
        if self._initialized:
            return
            
        self.max_history = max_history
        self.inference_metrics: deque = deque(maxlen=max_history)
        self.detection_metrics: deque = deque(maxlen=max_history)
        self.session_start = datetime.utcnow()
        self.total_frames_processed = 0
        self.total_detections = 0
        self.total_persisted = 0
        self._initialized = True
    
    def record_inference(self, latency_ms: float, fps: float, detections_count: int, 
                        confidence_scores: Optional[List[float]] = None):
        """Record an inference cycle"""
        metric = InferenceMetric(
            timestamp=datetime.utcnow(),
            latency_ms=latency_ms,
            fps=fps,
            detections_count=detections_count,
            confidence_scores=confidence_scores or []
        )
        self.inference_metrics.append(metric)
        self.total_frames_processed += 1
        self.total_detections += detections_count
    
    def record_detection(self, weapon_detected: bool, weapon_type: Optional[str], 
                        confidence: float, persisted: bool, 
                        alert_latency_ms: float = 0.0,
                        false_positive: bool = False, false_negative: bool = False):
        """Record a detection event"""
        metric = DetectionMetric(
            timestamp=datetime.utcnow(),
            weapon_detected=weapon_detected,
            weapon_type=weapon_type,
            confidence=confidence,
            persisted=persisted,
            alert_latency_ms=alert_latency_ms,
            false_positive=false_positive,
            false_negative=false_negative
        )
        self.detection_metrics.append(metric)
        if persisted:
            self.total_persisted += 1
    
    def get_summary(self) -> Dict:
        """Get overall metrics summary"""
        inference_list = list(self.inference_metrics)
        detection_list = list(self.detection_metrics)
        
        # Inference stats
        if inference_list:
            latencies = [m.latency_ms for m in inference_list[-100:]]  # Last 100
            fps_values = [m.fps for m in inference_list[-100:]]
            avg_latency = sum(latencies) / len(latencies)
            avg_fps = sum(fps_values) / len(fps_values)
            all_confidences = []
            for m in inference_list[-100:]:
                all_confidences.extend(m.confidence_scores)
        else:
            avg_latency = avg_fps = 0
            all_confidences = []
        
        # Detection stats
        true_positives = sum(1 for m in detection_list if m.weapon_detected and not m.false_positive)
        false_positives = sum(1 for m in detection_list if m.false_positive)
        false_negatives = sum(1 for m in detection_list if m.false_negative)
        true_negatives = sum(1 for m in detection_list if not m.weapon_detected and not m.false_negative)
        
        total_detections = true_positives + false_positives
        total_positives_actual = true_positives + false_negatives
        
        precision = (true_positives / total_detections * 100) if total_detections > 0 else 0
        recall = (true_positives / total_positives_actual * 100) if total_positives_actual > 0 else 0
        
        # Persistence rate
        persisted_count = sum(1 for m in detection_list if m.persisted)
        persistence_rate = (persisted_count / len(detection_list) * 100) if detection_list else 0
        
        # Confidence distribution
        confidence_scores = [m.confidence for m in detection_list if m.weapon_detected]
        alert_latencies = [m.alert_latency_ms for m in detection_list if m.weapon_detected and m.alert_latency_ms > 0]
        
        uptime = datetime.utcnow() - self.session_start
        uptime_seconds = uptime.total_seconds()
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": int(uptime_seconds),
            "inference": {
                "avg_latency_ms": round(avg_latency, 2),
                "avg_fps": round(avg_fps, 2),
                "frames_processed": self.total_frames_processed,
                "avg_confidence": round(sum(all_confidences) / len(all_confidences), 3) if all_confidences else 0,
                "max_confidence": round(max(all_confidences), 3) if all_confidences else 0,
                "min_confidence": round(min(all_confidences), 3) if all_confidences else 0
            },
            "detection": {
                "total_detections": self.total_detections,
                "precision_percent": round(precision, 2),
                "recall_percent": round(recall, 2),
                "f1_score": round(2 * (precision * recall) / (precision + recall + 0.0001), 2),
                "false_positive_rate": round(false_positives / (false_positives + true_negatives + 0.0001) * 100, 2),
                "false_negative_rate": round(false_negatives / (true_positives + false_negatives + 0.0001) * 100, 2),
                "persistence_rate_percent": round(persistence_rate, 2),
                "avg_alert_latency_ms": round(sum(alert_latencies) / len(alert_latencies), 2) if alert_latencies else 0,
                "true_positives": true_positives,
                "false_positives": false_positives,
                "true_negatives": true_negatives,
                "false_negatives": false_negatives,
                "avg_confidence_score": round(sum(confidence_scores) / len(confidence_scores), 3) if confidence_scores else 0
            }
        }
    
    def get_time_series(self, minutes: int = 10) -> Dict:
        """Get time series data for the last N minutes"""
        cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)
        
        inference_data = [
            m.to_dict() for m in self.inference_metrics 
            if m.timestamp >= cutoff_time
        ]
        
        detection_data = [
            m.to_dict() for m in self.detection_metrics 
            if m.timestamp >= cutoff_time
        ]
        
        return {
            "inference": inference_data,
            "detection": detection_data
        }
    
    def reset(self):
        """Reset all metrics"""
        self.inference_metrics.clear()
        self.detection_metrics.clear()
        self.session_start = datetime.utcnow()
        self.total_frames_processed = 0
        self.total_detections = 0
        self.total_persisted = 0


# Global instance
metrics_service = MetricsService()
