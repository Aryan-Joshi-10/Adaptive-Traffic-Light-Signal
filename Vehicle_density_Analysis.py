import cv2
import torch
import numpy as np
from ultralytics import YOLO
import time
import json

class LaneVehicleCounter:
    def __init__(self, model_path, class_names):
        # GPU optimization
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.half = True if self.device == "cuda" else False
        
        # Processing parameters
        self.imgsz = 320
        self.batch_size = 4
        self.frame_interval = 3  # Process every 5 seconds
        self.conf_threshold = 0.4
        self.display_results = False
        
        # Initialize model
        self.model = self.initialize_model(model_path)
        self.class_names = class_names

    def initialize_model(self, model_path):
        """Optimize model for Apple M1"""
        model = YOLO(model_path)
        if self.device == "cpu":
            model = model.to('mps')  # Use Apple Metal Performance Shaders
        return model

    def process_video(self, video_path, lane_id):
        """Process video at 5-second intervals"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            print(f"Error: Could not open video {video_path}")
            return None

        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps

        # Calculate target times (5, 10, 15 seconds)
        target_times = [t for t in np.arange(0, duration, self.frame_interval)]
        target_frames = [int(t * fps) for t in target_times]
        
        # Initialize counters
        total_vehicle_count = {name: 0 for name in self.class_names}
        processed_frames = 0
        current_target = 0

        while cap.isOpened() and current_target < len(target_frames):
            # Seek to target frame
            cap.set(cv2.CAP_PROP_POS_FRAMES, target_frames[current_target])
            ret, frame = cap.read()
            
            if not ret:
                break

            # Process frame
            results = self.model(
                frame,
                imgsz=self.imgsz,
                conf=0.3,
                iou=0.5,
                batch=self.batch_size,
                device=self.device,
                half=self.half,
                verbose=False
            )

            # Count vehicles
            current_count = {name: 0 for name in self.class_names}
            for result in results:
                for box in result.boxes:
                    if box.conf.item() > self.conf_threshold:
                        class_name = self.class_names[int(box.cls.item())]
                        current_count[class_name] += 1

            # Update totals
            for vehicle, count in current_count.items():
                total_vehicle_count[vehicle] += count
                
            processed_frames += 1
            current_target += 1

            # Memory management
            del results
            if self.device == "cuda":
                torch.cuda.empty_cache()

        cap.release()
        
        # Calculate averages
        avg_counts = {k: v/processed_frames for k,v in total_vehicle_count.items()} if processed_frames else {}
        
        return {
            'lane_id': lane_id,
            'processed_frames': processed_frames,
            'total_count': total_vehicle_count,
            'avg_count': avg_counts
        }

    def analyze_lanes(self, video_paths):
        """Parallel processing implementation"""
        from concurrent.futures import ThreadPoolExecutor
        
        lane_results = []
        with ThreadPoolExecutor() as executor:
            futures = []
            for i, path in enumerate(video_paths):
                futures.append(executor.submit(
                    self.process_video, 
                    path, 
                    i+1
                ))
            
            for future in futures:
                result = future.result()
                if result: lane_results.append(result)

        # Save results
        with open('lane_vehicle_counts.json', 'w') as f:
            json.dump(lane_results, f, indent=2)

        return self.determine_max_density_lane(lane_results)
    

    def determine_max_density_lane(self, lane_results):
        """Determine which lane has the highest vehicle density"""
        max_density = -1
        max_lane = None

        for result in lane_results:
            # Calculate total vehicles across all classes
            total_vehicles = sum(result['total_count'].values())

            if total_vehicles > max_density:
                max_density = total_vehicles
                max_lane = result

        if max_lane:
            print(f"\n→ Lane {max_lane['lane_id']} has the highest vehicle density with {max_density} vehicles")
            return max_lane
        return None
    
# Updated video paths (fixed formatting)
video_paths = [
    "/Users/aryanjoshi/Documents/College/2nd Year/test2/video.mp4",  # Lane 1
    "/Users/aryanjoshi/Documents/College/2nd Year/test2/video2.mp4",  # Lane 2
    "/Users/aryanjoshi/Documents/College/2nd Year/test2/video3.mp4",  # Lane 3
    "/Users/aryanjoshi/Documents/College/2nd Year/test2/video4.mp4"  # Lane 3
    # Add more video paths as needed
]

# Initialize with TensorRT model
model_path = "/Users/aryanjoshi/Documents/College/2nd Year/test2/best.pt"

counter = LaneVehicleCounter(model_path, [
    '3 or 4 tyre vehicles',
    'heavy vehicles',
    'Ambulance',
    'motorcycle'
])

# Process lanes
max_density_lane = counter.analyze_lanes(video_paths)