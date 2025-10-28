import cv2
import os
import json
from pathlib import Path
from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector
from api_client import qianwen_client, ali_asr_client


class VideoProcessor:
    """视频处理器：负责镜头分割、关键帧提取等"""

    def __init__(self, video_path, output_dir):
        self.video_path = video_path
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.scenes = []
        self.keyframes = []

    def detect_scenes(self, threshold=27.0):
        """
        检测视频镜头分割点

        Args:
            threshold: 场景检测阈值（0-100），越低越敏感

        Returns:
            list: 场景列表，每个场景包含开始和结束时间
        """
        video_manager = VideoManager([self.video_path])
        scene_manager = SceneManager()
        scene_manager.add_detector(ContentDetector(threshold=threshold))

        # 开始视频处理
        video_manager.start()
        scene_manager.detect_scenes(frame_source=video_manager)

        # 获取检测到的场景列表
        scene_list = scene_manager.get_scene_list()

        self.scenes = []
        for i, scene in enumerate(scene_list, start=1):
            start_time = scene[0].get_seconds()
            end_time = scene[1].get_seconds()

            self.scenes.append({
                'scene_id': i,
                'start_time': start_time,
                'end_time': end_time,
                'duration': end_time - start_time
            })

        video_manager.release()

        return self.scenes

    def extract_keyframes(self, num_keyframes=3):
        """
        从每个镜头中提取关键帧

        Args:
            num_keyframes: 每个镜头提取的关键帧数量

        Returns:
            list: 关键帧信息列表
        """
        if not self.scenes:
            self.detect_scenes()

        cap = cv2.VideoCapture(self.video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)

        all_keyframes = []

        for scene in self.scenes:
            scene_id = scene['scene_id']
            start_time = scene['start_time']
            end_time = scene['end_time']
            duration = scene['duration']

            # 为每个镜头创建文件夹
            scene_dir = self.output_dir / f"scene_{scene_id:03d}"
            scene_dir.mkdir(exist_ok=True)

            # 在镜头时间范围内均匀提取关键帧
            keyframe_times = []
            if duration > 0:
                interval = duration / (num_keyframes + 1)
                for i in range(1, num_keyframes + 1):
                    keyframe_times.append(start_time + interval * i)
            else:
                keyframe_times.append(start_time)

            scene_keyframes = []

            for i, time_point in enumerate(keyframe_times, start=1):
                frame_number = int(time_point * fps)
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
                ret, frame = cap.read()

                if ret:
                    # 保存关键帧
                    keyframe_filename = f"keyframe_{i:02d}.jpg"
                    keyframe_path = scene_dir / keyframe_filename

                    cv2.imwrite(str(keyframe_path), frame)

                    keyframe_info = {
                        'scene_id': scene_id,
                        'keyframe_id': i,
                        'time': time_point,
                        'path': str(keyframe_path),
                        'filename': keyframe_filename
                    }

                    scene_keyframes.append(keyframe_info)
                    all_keyframes.append(keyframe_info)

            # 保存场景的第一帧作为缩略图
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(start_time * fps))
            ret, frame = cap.read()
            if ret:
                thumbnail_path = scene_dir / "thumbnail.jpg"
                cv2.imwrite(str(thumbnail_path), frame)

        cap.release()
        self.keyframes = all_keyframes

        return all_keyframes

    def analyze_video_content(self):
        """
        使用千问大模型分析视频内容

        Returns:
            dict: 每个镜头的分析结果
        """
        if not self.scenes or not self.keyframes:
            self.extract_keyframes()

        analysis_results = []

        for scene in self.scenes:
            scene_id = scene['scene_id']
            scene_dir = self.output_dir / f"scene_{scene_id:03d}"

            # 使用第一个关键帧进行分析
            thumbnail_path = scene_dir / "thumbnail.jpg"

            if thumbnail_path.exists():
                print(f"正在分析镜头 {scene_id}...")
                result = qianwen_client.analyze_video_frame(str(thumbnail_path))

                scene_analysis = {
                    'scene_id': scene_id,
                    'start_time': scene['start_time'],
                    'end_time': scene['end_time'],
                    'analysis': result.get('content', '') if result.get('success') else '',
                    'error': result.get('error') if not result.get('success') else None
                }

                analysis_results.append(scene_analysis)

                # 保存分析结果到场景文件夹
                with open(scene_dir / 'analysis.json', 'w', encoding='utf-8') as f:
                    json.dump(scene_analysis, f, ensure_ascii=False, indent=2)

        return analysis_results

    def extract_audio_and_transcribe(self):
        """
        提取音频并使用阿里云ASR生成台词

        Returns:
            dict: 每个镜头的台词
        """
        if not self.scenes:
            self.detect_scenes()

        # 提取整个视频的音频
        audio_path = self.output_dir / "audio.wav"
        ali_asr_client.extract_audio_from_video(self.video_path, str(audio_path))

        transcriptions = []

        for scene in self.scenes:
            scene_id = scene['scene_id']
            start_time = scene['start_time']
            duration = scene['duration']

            print(f"正在识别镜头 {scene_id} 的语音...")
            result = ali_asr_client.recognize_speech(
                str(audio_path),
                start_time=start_time,
                duration=duration
            )

            transcription = {
                'scene_id': scene_id,
                'start_time': start_time,
                'end_time': scene['end_time'],
                'text': result.get('text', '') if result.get('success') else '',
                'segments': result.get('segments', []),
                'error': result.get('error') if not result.get('success') else None
            }

            transcriptions.append(transcription)

            # 保存台词到场景文件夹
            scene_dir = self.output_dir / f"scene_{scene_id:03d}"
            with open(scene_dir / 'transcription.json', 'w', encoding='utf-8') as f:
                json.dump(transcription, f, ensure_ascii=False, indent=2)

        return transcriptions

    def process_video(self):
        """
        完整的视频处理流程

        Returns:
            dict: 包含所有处理结果的字典
        """
        print("步骤1: 检测镜头分割...")
        scenes = self.detect_scenes()

        print(f"检测到 {len(scenes)} 个镜头")

        print("\n步骤2: 提取关键帧...")
        keyframes = self.extract_keyframes()

        print(f"提取了 {len(keyframes)} 个关键帧")

        print("\n步骤3: 分析视频内容...")
        analysis = self.analyze_video_content()

        print("\n步骤4: 提取音频并生成台词...")
        transcriptions = self.extract_audio_and_transcribe()

        # 汇总结果
        results = {
            'video_path': self.video_path,
            'output_dir': str(self.output_dir),
            'total_scenes': len(scenes),
            'scenes': []
        }

        for scene in scenes:
            scene_id = scene['scene_id']

            # 找到对应的分析和台词
            scene_analysis = next((a for a in analysis if a['scene_id'] == scene_id), {})
            scene_transcription = next((t for t in transcriptions if t['scene_id'] == scene_id), {})

            scene_data = {
                **scene,
                'script': scene_analysis.get('analysis', ''),
                'dialogue': scene_transcription.get('text', ''),
                'dialogue_segments': scene_transcription.get('segments', []),
                'keyframes': [kf for kf in keyframes if kf['scene_id'] == scene_id],
                'folder': f"scene_{scene_id:03d}"
            }

            results['scenes'].append(scene_data)

        # 保存总结果
        with open(self.output_dir / 'video_analysis.json', 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        print("\n处理完成!")
        return results
