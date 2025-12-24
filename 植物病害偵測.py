import cv2
import numpy as np
import os
import glob
import random
import shutil
import csv
import ctypes

def smart_plant_analyzer(sample_count=5):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    source_pool = os.path.join(base_dir, 'Tomato_Data')
    input_dir = os.path.join(base_dir, 'input_folder')
    output_dir = os.path.join(base_dir, 'output_folder')
    report_file = os.path.join(base_dir, '檢查結果.csv')

    severe_count = 0

    for folder in [input_dir, output_dir]:
        if os.path.exists(folder):
            shutil.rmtree(folder)
        os.makedirs(folder, exist_ok=True)
    
    with open(report_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(['標記影像檔名', '病變比例(%)', '緊急程度', '處理建議'])

    all_images = glob.glob(os.path.join(source_pool, "**", "*.*"), recursive=True)
    valid_images = [f for f in all_images if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    
    if not valid_images:
        print(f" 錯誤：找不到圖片，請檢查照片資料夾。")
        return

    selected_samples = random.sample(valid_images, min(len(valid_images), sample_count))
    print(f" 隨機選取 {len(selected_samples)} 張圖片進行分析...")

    for path in selected_samples:
        original_name = os.path.basename(path)
        output_name = f"檢測{original_name}"
        
        temp_path = os.path.join(input_dir, original_name)
        shutil.copy(path, temp_path)
        
        img_data = np.fromfile(temp_path, dtype=np.uint8)
        img = cv2.imdecode(img_data, cv2.IMREAD_COLOR)

        if img is None: continue

        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, np.array([10, 40, 40]), np.array([30, 255, 255]))
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        disease_px = cv2.countNonZero(mask)
        ratio = (disease_px / (img.shape[0] * img.shape[1])) * 100

        if ratio <= 20:
            color, urgency = (180, 180, 255), "次要緊急"
            advice = "輕微病徵，增加通風後多留意觀察。"
        elif 20 < ratio <= 70:
            color, urgency = (0, 0, 255), "緊急"
            advice = "病變區域過大，請對植株進行治療。"
        else:
            color, urgency = (0, 0, 139), "非常緊急"
            advice = "嚴重病變，請立即銷毀病變植株，以防擴散。"
            severe_count += 1

        cv2.drawContours(img, contours, -1, color, 2)

        save_path = os.path.join(output_dir, output_name)
        _, img_encode = cv2.imencode('.jpg', img)
        img_encode.tofile(save_path)
        
        with open(report_file, 'a', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow([output_name, f"{ratio:.1f}%", urgency, advice])
        
        print(f" 完成分析: {output_name}")

    print(f"\n 任務結束！圖片與報表已同步更新。")

    if severe_count > 0:
        ctypes.windll.user32.MessageBoxW(
            0, 
            f"警報：偵測到 {severe_count} 處「非常緊急」之病變植株！\n請立即開啟報表確認防治建議。", 
            "植株病害偵測系統 - 高風險預警", 
            0x30 
        )

    try:
        os.startfile(output_dir)
        os.startfile(report_file)
    except Exception as e:
        print(f"無法自動開啟檔案: {e}")

if __name__ == "__main__":
    smart_plant_analyzer(sample_count=5)