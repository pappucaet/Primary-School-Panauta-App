import os
#os.environ['KIVY_TEXT'] = 'pango'
import sys
import shutil

os.environ["OPENBLAS_NUM_THREADS"] = "1"

from kivy.utils import platform as kivy_platform
if kivy_platform == 'win':
    try:
        import PIL
        os.environ.setdefault('KIVY_TEXT', 'pil')
    except Exception:
        pass

from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.clock import Clock
if kivy_platform == 'win':
    try:
        import ctypes
        from ctypes import wintypes
        rect = wintypes.RECT()
        ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(rect), 0)  # SPI_GETWORKAREA (Taskbar छोड़कर)
        Window.borderless = True
        Window.left = rect.left
        Window.top = rect.top
        Window.size = (rect.right - rect.left, rect.bottom - rect.top)
    except Exception:
        Window.maximize()
else:
    Window.softinput_mode = 'below_target'

if hasattr(sys, '_MEIPASS'):
    RESOURCE_DIR = sys._MEIPASS
else:
    RESOURCE_DIR = os.path.dirname(os.path.abspath(__file__))

def get_exe_safe_path(filename):
    exe_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else ''
    for folder in [RESOURCE_DIR, exe_dir]:
        if folder:
            full_path = os.path.join(folder, filename)
            if os.path.exists(full_path):
                return full_path
    return filename

def resolve_local_photo_path(saved_path, default_folder=""):
    if not saved_path or str(saved_path).strip().lower() in ['nan', 'none', '']:
        return ""
    clean_p = str(saved_path).strip().replace('\\', '/')
    if os.path.exists(clean_p):
        return os.path.abspath(clean_p)
    base_name = os.path.basename(clean_p)
    search_dirs = [default_folder] if default_folder else []
    search_dirs.extend(['SMC_Photos', 'Cook_Photos', 'School_Photo_Gallery', 'student_photos', 'staff_photos', 'Bulletin_Uploads'])
    for d in search_dirs:
        if d:
            candidate = os.path.join(d, base_name)
            if os.path.exists(candidate):
                return os.path.abspath(candidate)
    return ""

if kivy_platform == 'android':
    try:
        from android.storage import app_storage_path
        DATA_DIR = app_storage_path()
    except Exception:
        DATA_DIR = os.path.expanduser('~')
    PUBLIC_EXPORT_DIR = '/storage/emulated/0/Download/Primary_School_Panauta'
else:
    DATA_DIR = os.path.join(os.path.expanduser('~'), 'Documents', 'Primary_School_Panauta_Data')
    PUBLIC_EXPORT_DIR = DATA_DIR

os.makedirs(DATA_DIR, exist_ok=True)
try:
    os.makedirs(PUBLIC_EXPORT_DIR, exist_ok=True)
except Exception:
    PUBLIC_EXPORT_DIR = DATA_DIR
os.chdir(DATA_DIR)

def compress_image_under_30kb(src_path, dest_path, max_kb=28):
    try:
        abs_src = os.path.abspath(src_path)
        abs_dest = os.path.abspath(dest_path)
        os.makedirs(os.path.dirname(abs_dest), exist_ok=True)
        tmp_out = abs_dest + ".tmp_cmp.jpg"

        compressed_ok = False
        try:
            from PIL import Image as PILImage
            img = PILImage.open(abs_src)
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            img.thumbnail((320, 400))
            quality = 75
            while quality >= 15:
                img.save(tmp_out, format="JPEG", quality=quality, optimize=True)
                if os.path.getsize(tmp_out) <= max_kb * 1024:
                    break
                quality -= 10
            compressed_ok = os.path.exists(tmp_out)
        except ImportError:
            if kivy_platform == 'android':
                from jnius import autoclass
                BitmapFactory = autoclass('android.graphics.BitmapFactory')
                Bitmap = autoclass('android.graphics.Bitmap')
                FileOutputStream = autoclass('java.io.FileOutputStream')
                CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')
                bmp = BitmapFactory.decodeFile(abs_src)
                if bmp:
                    scaled = Bitmap.createScaledBitmap(bmp, 240, 300, True)
                    q = 75
                    while q >= 15:
                        fos = FileOutputStream(tmp_out)
                        scaled.compress(CompressFormat.JPEG, q, fos)
                        fos.close()
                        if os.path.getsize(tmp_out) <= max_kb * 1024:
                            break
                        q -= 15
                    compressed_ok = os.path.exists(tmp_out)

        if compressed_ok and os.path.exists(tmp_out):
            if os.path.exists(abs_dest):
                try: os.remove(abs_dest)
                except Exception: pass
            os.replace(tmp_out, abs_dest)
            return abs_dest

        if abs_src != abs_dest:
            shutil.copyfile(abs_src, abs_dest)
        return abs_dest
    except Exception:
        return src_path

# ✂️ [35mm x 45mm PASSPORT PHOTO CROPPER]: फोटो कैप्चर के बाद क्रॉप और <30KB कंप्रेस इंजन
def open_passport_crop_popup(raw_img_path, final_save_path, on_cropped_callback):
    from kivy.uix.popup import Popup
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.floatlayout import FloatLayout
    from kivy.uix.image import Image
    from kivy.uix.button import Button
    from kivy.uix.label import Label
    from kivy.uix.slider import Slider
    from kivy.graphics import Color, Line, Rectangle

    if not raw_img_path or not os.path.exists(raw_img_path):
        return

    is_mob = (kivy_platform != 'win')
    root_box = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))

    lbl_guide = Label(
        text='Drag Frame on Face & Adjust Size (35mm x 45mm Passport Ratio)',
        size_hint_y=None,
        height=dp(26),
        font_size=sp(12.5) if is_mob else 13,
        bold=True,
        color=(1, 1, 0.7, 1),
        halign='center'
    )
    lbl_guide.bind(size=lbl_guide.setter('text_size'))
    root_box.add_widget(lbl_guide)

    stage = FloatLayout(size_hint=(1, 1))
    with stage.canvas.before:
        Color(0.08, 0.08, 0.08, 1)
        stage.bg_r = Rectangle(size=stage.size, pos=stage.pos)
    stage.bind(size=lambda ins, val: setattr(stage.bg_r, 'size', ins.size),
               pos=lambda ins, val: setattr(stage.bg_r, 'pos', ins.pos))

    img_w = Image(source=raw_img_path, allow_stretch=True, keep_ratio=True, nocache=True,
                  size_hint=(1, 1), pos_hint={'center_x': 0.5, 'center_y': 0.5})
    img_w.reload()
    stage.add_widget(img_w)

    # 35mm x 45mm (7:9 अनुपात) वाला मूवेबल क्रॉप फ्रेम
    crop_state = {'scale': 0.72, 'cx': 0.5, 'cy': 0.5, 'dragging': False, 'last_x': 0, 'last_y': 0}

    with stage.canvas.after:
        Color(0.0, 0.95, 0.35, 1)
        crop_border = Line(rectangle=(0, 0, 100, 128), width=2.2)
        Color(1, 1, 1, 0.45)
        grid_v1 = Line(points=[0, 0, 0, 0], width=1)
        grid_h1 = Line(points=[0, 0, 0, 0], width=1)

    def _get_displayed_image_rect():
        iw, ih = img_w.norm_image_size
        if iw <= 0 or ih <= 0:
            iw, ih = stage.width, stage.height
        ix = stage.center_x - iw / 2.0
        iy = stage.center_y - ih / 2.0
        return ix, iy, iw, ih

    def _update_crop_overlay(*args):
        ix, iy, iw, ih = _get_displayed_image_rect()
        ratio = 35.0 / 45.0  # 35mm width / 45mm height
        max_h = ih * crop_state['scale']
        max_w = max_h * ratio
        if max_w > iw * 0.95:
            max_w = iw * 0.95
            max_h = max_w / ratio

        cx_px = ix + iw * crop_state['cx']
        cy_px = iy + ih * crop_state['cy']

        rx = max(ix, min(cx_px - max_w / 2.0, ix + iw - max_w))
        ry = max(iy, min(cy_px - max_h / 2.0, iy + ih - max_h))

        crop_state['cx'] = (rx + max_w / 2.0 - ix) / max(iw, 1)
        crop_state['cy'] = (ry + max_h / 2.0 - iy) / max(ih, 1)

        crop_border.rectangle = (rx, ry, max_w, max_h)
        grid_v1.points = [rx + max_w / 2.0, ry, rx + max_w / 2.0, ry + max_h]
        grid_h1.points = [rx, ry + max_h * 0.58, rx + max_w, ry + max_h * 0.58]

    def _on_stage_touch_down(ins, touch):
        if stage.collide_point(*touch.pos):
            crop_state['dragging'] = True
            crop_state['last_x'], crop_state['last_y'] = touch.pos
            return True
        return False

    def _on_stage_touch_move(ins, touch):
        if crop_state['dragging']:
            ix, iy, iw, ih = _get_displayed_image_rect()
            dx = (touch.x - crop_state['last_x']) / max(iw, 1)
            dy = (touch.y - crop_state['last_y']) / max(ih, 1)
            crop_state['cx'] = max(0.05, min(0.95, crop_state['cx'] + dx))
            crop_state['cy'] = max(0.05, min(0.95, crop_state['cy'] + dy))
            crop_state['last_x'], crop_state['last_y'] = touch.pos
            _update_crop_overlay()
            return True
        return False

    def _on_stage_touch_up(ins, touch):
        crop_state['dragging'] = False
        return False

    stage.bind(size=_update_crop_overlay, pos=_update_crop_overlay)
    stage.bind(on_touch_down=_on_stage_touch_down, on_touch_move=_on_stage_touch_move, on_touch_up=_on_stage_touch_up)
    root_box.add_widget(stage)

    # ज़ूम / साइज़ स्लाइडर
    slider_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(36), spacing=dp(8))
    slider_row.add_widget(Label(text='Frame Size:', size_hint_x=None, width=dp(85), bold=True, color=(1, 1, 1, 1), font_size=sp(12)))
    zoom_slider = Slider(min=0.35, max=0.98, value=0.72)

    def _on_slider_val(ins, val):
        crop_state['scale'] = val
        _update_crop_overlay()

    zoom_slider.bind(value=_on_slider_val)
    slider_row.add_widget(zoom_slider)
    root_box.add_widget(slider_row)

    btn_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(44), spacing=dp(10))
    btn_crop_ok = Button(text='CROP & SAVE (<30KB)', background_normal='', background_color=(0.05, 0.58, 0.25, 1), bold=True, font_size=sp(13))
    btn_crop_cancel = Button(text='CANCEL', background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(13))
    btn_row.add_widget(btn_crop_ok)
    btn_row.add_widget(btn_crop_cancel)
    root_box.add_widget(btn_row)

    pop = Popup(
        title='Passport Photo Cropper (35mm x 45mm)',
        content=root_box,
        size_hint=(0.95, 0.86) if is_mob else (0.56, 0.85),
        auto_dismiss=False,
        background='',
        background_color=(0.12, 0.12, 0.12, 0.98)
    )
    btn_crop_cancel.bind(on_press=pop.dismiss)

    def _execute_crop_and_compress(ins):
        try:
            ix, iy, iw, ih = _get_displayed_image_rect()
            rx, ry, rw, rh = crop_border.rectangle

            # सामान्यीकृत क्रॉप निर्देशांक (0.0 से 1.0 के बीच, ऊपर-बाएँ मूल बिंदु के साथ)
            left_frac = max(0.0, min(1.0, (rx - ix) / max(iw, 1)))
            right_frac = max(0.0, min(1.0, (rx + rw - ix) / max(iw, 1)))
            top_frac = max(0.0, min(1.0, 1.0 - ((ry + rh - iy) / max(ih, 1))))
            bottom_frac = max(0.0, min(1.0, 1.0 - ((ry - iy) / max(ih, 1))))

            cropped_temp = final_save_path + ".raw_crop.jpg"
            os.makedirs(os.path.dirname(os.path.abspath(final_save_path)), exist_ok=True)

            try:
                from PIL import Image as PILImage
                im_pil = PILImage.open(raw_img_path)
                if im_pil.mode in ("RGBA", "P"):
                    im_pil = im_pil.convert("RGB")
                orig_w, orig_h = im_pil.size
                box = (
                    int(left_frac * orig_w),
                    int(top_frac * orig_h),
                    max(int(right_frac * orig_w), int(left_frac * orig_w) + 10),
                    max(int(bottom_frac * orig_h), int(top_frac * orig_h) + 10)
                )
                im_cropped = im_pil.crop(box)
                # 35mm x 45mm मानक पासपोर्ट पिक्सेल आयाम (350 x 450)
                im_cropped = im_cropped.resize((350, 450), PILImage.LANCZOS)
                im_cropped.save(cropped_temp, format="JPEG", quality=92)
            except ImportError:
                if kivy_platform == 'android':
                    from jnius import autoclass
                    BitmapFactory = autoclass('android.graphics.BitmapFactory')
                    Bitmap = autoclass('android.graphics.Bitmap')
                    FileOutputStream = autoclass('java.io.FileOutputStream')
                    CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')
                    bmp = BitmapFactory.decodeFile(raw_img_path)
                    if bmp:
                        ow, oh = bmp.getWidth(), bmp.getHeight()
                        x1 = max(0, int(left_frac * ow))
                        y1 = max(0, int(top_frac * oh))
                        cw = max(10, min(ow - x1, int((right_frac - left_frac) * ow)))
                        ch = max(10, min(oh - y1, int((bottom_frac - top_frac) * oh)))
                        sub_bmp = Bitmap.createBitmap(bmp, x1, y1, cw, ch)
                        scaled_bmp = Bitmap.createScaledBitmap(sub_bmp, 350, 450, True)
                        fos = FileOutputStream(cropped_temp)
                        scaled_bmp.compress(CompressFormat.JPEG, 92, fos)
                        fos.close()
                else:
                    shutil.copyfile(raw_img_path, cropped_temp)

            final_compressed = compress_image_under_30kb(cropped_temp, final_save_path, max_kb=28)
            if os.path.exists(cropped_temp):
                try:
                    os.remove(cropped_temp)
                except Exception:
                    pass

            pop.dismiss()
            if on_cropped_callback:
                on_cropped_callback(final_compressed)
        except Exception as crop_err:
            print("Crop Error:", str(crop_err))
            fallback_p = compress_image_under_30kb(raw_img_path, final_save_path, max_kb=28)
            pop.dismiss()
            if on_cropped_callback:
                on_cropped_callback(fallback_p)

    btn_crop_ok.bind(on_press=_execute_crop_and_compress)
    pop.open()
    Clock.schedule_once(_update_crop_overlay, 0.12)

# ✂️ 📋 [SMART REGISTER SPLIT-COLUMN CROPPER]: बाएँ (क्रम/SR/नाम) + दाएँ (आज की तारीख कॉलम) को एक साथ जोड़ने वाला इंजन
def open_register_split_crop_popup(raw_img_path, final_save_path, mode_type="student", on_done_callback=None):
    from kivy.uix.popup import Popup
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.floatlayout import FloatLayout
    from kivy.uix.image import Image
    from kivy.uix.button import Button
    from kivy.uix.label import Label
    from kivy.graphics import Color, Line, Rectangle

    if not raw_img_path or not os.path.exists(raw_img_path):
        return

    is_mob = (kivy_platform != 'win')
    root = BoxLayout(orientation='vertical', padding=dp(8), spacing=dp(6))

    guide_txt = (
        "Drag GREEN box on [Sr/Name] & YELLOW box on [Today's Date Column]:"
        if mode_type == "student"
        else "Drag GREEN box on [Teacher Name] & YELLOW box on [Today's Date Column]:"
    )
    lbl_top = Label(
        text=guide_txt,
        size_hint_y=None,
        height=dp(32),
        font_size=sp(11.5) if is_mob else 12.5,
        bold=True,
        color=(1, 1, 0.7, 1),
        halign='center'
    )
    lbl_top.bind(size=lbl_top.setter('text_size'))
    root.add_widget(lbl_top)

    stage = FloatLayout(size_hint=(1, 1))
    with stage.canvas.before:
        Color(0.06, 0.06, 0.06, 1)
        stage.bg_r = Rectangle(size=stage.size, pos=stage.pos)
    stage.bind(size=lambda ins, val: setattr(stage.bg_r, 'size', ins.size),
               pos=lambda ins, val: setattr(stage.bg_r, 'pos', ins.pos))

    img_w = Image(source=raw_img_path, allow_stretch=True, keep_ratio=True, nocache=True,
                  size_hint=(1, 1), pos_hint={'center_x': 0.5, 'center_y': 0.5})
    img_w.reload()
    stage.add_widget(img_w)

    # दोनों बॉक्स के डिफ़ॉल्ट अनुपात (0.0 से 1.0)
    state = {
        'l_x1': 0.02, 'l_x2': 0.34 if mode_type == "student" else 0.23,
        'r_x1': 0.62, 'r_x2': 0.74,
        'y1': 0.05, 'y2': 0.96,
        'active_handle': None, 'last_x': 0, 'last_y': 0
    }

    with stage.canvas.after:
        Color(0.1, 0.95, 0.35, 1)  # बायाँ बॉक्स (हरा - नाम / SR)
        left_rect = Line(rectangle=(0, 0, 50, 100), width=2.2)
        Color(1.0, 0.85, 0.0, 1)   # दायाँ बॉक्स (पीला - आज की तारीख कॉलम)
        right_rect = Line(rectangle=(100, 0, 30, 100), width=2.2)

    def _img_rect():
        iw, ih = img_w.norm_image_size
        if iw <= 0 or ih <= 0:
            iw, ih = stage.width, stage.height
        return stage.center_x - iw / 2.0, stage.center_y - ih / 2.0, iw, ih

    def _redraw_boxes(*args):
        ix, iy, iw, ih = _img_rect()
        by = iy + ih * state['y1']
        bh = ih * (state['y2'] - state['y1'])

        lx = ix + iw * state['l_x1']
        lw = max(dp(18), iw * (state['l_x2'] - state['l_x1']))
        left_rect.rectangle = (lx, by, lw, bh)

        rx = ix + iw * state['r_x1']
        rw = max(dp(14), iw * (state['r_x2'] - state['r_x1']))
        right_rect.rectangle = (rx, by, rw, bh)

    def _on_down(ins, touch):
        if not stage.collide_point(*touch.pos):
            return False
        ix, iy, iw, ih = _img_rect()
        nx = (touch.x - ix) / max(iw, 1)
        state['last_x'], state['last_y'] = touch.pos

        # जिस बॉक्स या किनारे के सबसे पास टच हो, उसे चुनें
        if abs(nx - state['r_x1']) < 0.04:
            state['active_handle'] = 'r_left'
        elif abs(nx - state['r_x2']) < 0.04:
            state['active_handle'] = 'r_right'
        elif state['r_x1'] <= nx <= state['r_x2']:
            state['active_handle'] = 'r_move'
        elif abs(nx - state['l_x2']) < 0.04:
            state['active_handle'] = 'l_right'
        elif state['l_x1'] <= nx <= state['l_x2']:
            state['active_handle'] = 'l_move'
        else:
            state['active_handle'] = 'r_move'
        return True

    def _on_move(ins, touch):
        if not state['active_handle']:
            return False
        ix, iy, iw, ih = _img_rect()
        dx = (touch.x - state['last_x']) / max(iw, 1)
        state['last_x'] = touch.x
        h = state['active_handle']

        if h == 'l_move':
            w = state['l_x2'] - state['l_x1']
            nx1 = max(0.0, min(0.55 - w, state['l_x1'] + dx))
            state['l_x1'], state['l_x2'] = nx1, nx1 + w
        elif h == 'l_right':
            state['l_x2'] = max(state['l_x1'] + 0.08, min(0.60, state['l_x2'] + dx))
        elif h == 'r_move':
            w = state['r_x2'] - state['r_x1']
            nx1 = max(0.20, min(1.0 - w, state['r_x1'] + dx))
            state['r_x1'], state['r_x2'] = nx1, nx1 + w
        elif h == 'r_left':
            state['r_x1'] = max(0.20, min(state['r_x2'] - 0.03, state['r_x1'] + dx))
        elif h == 'r_right':
            state['r_x2'] = max(state['r_x1'] + 0.03, min(1.0, state['r_x2'] + dx))

        _redraw_boxes()
        return True

    def _on_up(ins, touch):
        state['active_handle'] = None
        return False

    stage.bind(size=_redraw_boxes, pos=_redraw_boxes)
    stage.bind(on_touch_down=_on_down, on_touch_move=_on_move, on_touch_up=_on_up)
    root.add_widget(stage)

    btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
    btn_ok = Button(text='CROP & ADD PAGE', background_normal='', background_color=(0.05, 0.58, 0.25, 1), bold=True, font_size=sp(12.5))
    btn_skip = Button(text='USE FULL PAGE', background_normal='', background_color=(0.25, 0.35, 0.45, 1), bold=True, font_size=sp(12))
    btn_row.add_widget(btn_ok)
    btn_row.add_widget(btn_skip)
    root.add_widget(btn_row)

    pop = Popup(
        title='Smart Register Column Cropper (Name + Date)',
        content=root,
        size_hint=(0.96, 0.88) if is_mob else (0.65, 0.85),
        auto_dismiss=False,
        background='',
        background_color=(0.12, 0.12, 0.12, 0.98)
    )

    def _do_stitch_crop(ins):
        try:
            from PIL import Image as PILImage
            os.makedirs(os.path.dirname(os.path.abspath(final_save_path)), exist_ok=True)
            with PILImage.open(raw_img_path) as im:
                rgb = im.convert('RGB')
                ow, oh = rgb.size
                y_top = int((1.0 - state['y2']) * oh)
                y_bot = int((1.0 - state['y1']) * oh)

                left_part = rgb.crop((int(state['l_x1'] * ow), y_top, int(state['l_x2'] * ow), y_bot))
                right_part = rgb.crop((int(state['r_x1'] * ow), y_top, int(state['r_x2'] * ow), y_bot))

                gap = 12
                stitched = PILImage.new('RGB', (left_part.width + right_part.width + gap, left_part.height), (255, 255, 255))
                stitched.paste(left_part, (0, 0))
                stitched.paste(right_part, (left_part.width + gap, 0))
                stitched.save(final_save_path, format='JPEG', quality=94)

            if os.path.exists(raw_img_path) and os.path.abspath(raw_img_path) != os.path.abspath(final_save_path):
                try:
                    os.remove(raw_img_path)
                except Exception:
                    pass
            pop.dismiss()
            if on_done_callback:
                on_done_callback([final_save_path])
        except Exception as e:
            print("Split Crop Error:", str(e))
            pop.dismiss()
            if on_done_callback:
                on_done_callback([raw_img_path])

    def _use_full(ins):
        pop.dismiss()
        if on_done_callback:
            on_done_callback([raw_img_path])

    btn_ok.bind(on_press=_do_stitch_crop)
    btn_skip.bind(on_press=_use_full)
    pop.open()
    Clock.schedule_once(_redraw_boxes, 0.15)

def capture_mobile_camera_safe(save_path, on_success_callback, popup_func):
    try:
        from android.permissions import request_permissions, check_permission, Permission
        perms = [Permission.CAMERA, Permission.WRITE_EXTERNAL_STORAGE, Permission.READ_EXTERNAL_STORAGE]
        if hasattr(Permission, 'READ_MEDIA_IMAGES'):
            perms.append(Permission.READ_MEDIA_IMAGES)

        def _launch_camera():
            try:
                from jnius import autoclass
                from android import activity
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                Intent = autoclass('android.content.Intent')
                MediaStore = autoclass('android.provider.MediaStore')
                FileOutputStream = autoclass('java.io.FileOutputStream')
                CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')

                os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
                temp_cam_file = os.path.join(DATA_DIR, "raw_cam_" + os.path.basename(save_path))

                def on_activity_result(request_code, result_code, intent):
                    if request_code == 9001:
                        activity.unbind(on_activity_result=on_activity_result)
                        if result_code == -1 and intent is not None:
                            try:
                                extras = intent.getExtras()
                                if extras is not None:
                                    bmp = extras.get("data")
                                    if bmp is not None:
                                        fos = FileOutputStream(temp_cam_file)
                                        bmp.compress(CompressFormat.JPEG, 85, fos)
                                        fos.close()
                                        Clock.schedule_once(lambda dt: open_passport_crop_popup(temp_cam_file, save_path, on_success_callback), 0.1)
                                        return
                                data_uri = intent.getData()
                                if data_uri is not None:
                                    resolver = PythonActivity.mActivity.getContentResolver()
                                    inp = resolver.openInputStream(data_uri)
                                    with open(temp_cam_file, "wb") as f_out:
                                        buf = bytearray(8192)
                                        while True:
                                            n = inp.read(buf)
                                            if n <= 0: break
                                            f_out.write(bytes(buf[:n]))
                                    inp.close()
                                    Clock.schedule_once(lambda dt: open_passport_crop_popup(temp_cam_file, save_path, on_success_callback), 0.1)
                            except Exception as cap_err:
                                Clock.schedule_once(lambda dt: popup_func('Camera Save Info', str(cap_err)), 0.1)

                activity.bind(on_activity_result=on_activity_result)
                cam_intent = Intent(MediaStore.ACTION_IMAGE_CAPTURE)
                PythonActivity.mActivity.startActivityForResult(cam_intent, 9001)
            except Exception as cam_err:
                popup_func('Camera Info', f'Camera Error: {str(cam_err)}')

        if not check_permission(Permission.CAMERA):
            def _on_perm(permissions, grants):
                if any(grants):
                    Clock.schedule_once(lambda dt: _launch_camera(), 0.2)
                else:
                    popup_func('Permission Required', 'Please Allow Camera permission to capture photo.')
            request_permissions(perms, _on_perm)
        else:
            _launch_camera()
    except Exception as e:
        popup_func('Camera Info', f'Camera Error: {str(e)}')

# 📄 Windows + Android पर PDF/Excel को Download फ़ोल्डर में सेव कर सीधे Adobe PDF में खोलने का इंजन
def open_file_cross_platform(filepath, operation="open"):
    import os, shutil, time
    try:
        abs_path = os.path.abspath(filepath)
        if not os.path.exists(abs_path):
            return

        if kivy_platform == 'win':
            os.startfile(abs_path, operation)
            return

        if kivy_platform == 'android':
            # 1. फ़ाइल को सार्वजनिक Download/Primary_School_Panauta फ़ोल्डर में कॉपी करें
            target_dir = PUBLIC_EXPORT_DIR if 'PUBLIC_EXPORT_DIR' in globals() and PUBLIC_EXPORT_DIR else '/storage/emulated/0/Download/Primary_School_Panauta'
            os.makedirs(target_dir, exist_ok=True)
            pub_copy = os.path.join(target_dir, os.path.basename(abs_path))
            if os.path.abspath(pub_copy) != abs_path:
                shutil.copy2(abs_path, pub_copy)
            final_path = pub_copy if os.path.exists(pub_copy) else abs_path

            from jnius import autoclass
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Intent = autoclass('android.content.Intent')
            MediaScannerConnection = autoclass('android.media.MediaScannerConnection')
            MediaStoreFiles = autoclass('android.provider.MediaStore$Files')
            ContentUris = autoclass('android.content.ContentUris')
            Uri = autoclass('android.net.Uri')
            File = autoclass('java.io.File')

            context = PythonActivity.mActivity
            resolver = context.getContentResolver()

            if final_path.lower().endswith('.pdf'):
                mime = "application/pdf"
            elif final_path.lower().endswith(('.xlsx', '.xls')):
                mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            else:
                mime = "*/*"

            # 2. Android MediaStore में फ़ाइल को तुरंत रजिस्टर करें
            MediaScannerConnection.scanFile(context, [final_path], [mime], None)

            # 3. MediaStore से सुरक्षित content:// URI निकालें (ताकि Adobe Reader बिना ब्लॉक हुए खोले)
            content_uri = None
            for _ in range(5):
                try:
                    external_uri = MediaStoreFiles.getContentUri("external")
                    cursor = resolver.query(
                        external_uri,
                        ["_id"],
                        "_data=?",
                        [final_path],
                        None
                    )
                    if cursor is not None:
                        if cursor.moveToFirst():
                            row_id = cursor.getLong(0)
                            content_uri = ContentUris.withAppendedId(external_uri, row_id)
                        cursor.close()
                    if content_uri is not None:
                        break
                except Exception:
                    pass
                time.sleep(0.25)

            if content_uri is None:
                StrictMode = autoclass('android.os.StrictMode')
                VmPolicyBuilder = autoclass('android.os.StrictMode$VmPolicy$Builder')
                StrictMode.setVmPolicy(VmPolicyBuilder().build())
                content_uri = Uri.fromFile(File(final_path))

            # 4. पहले सीधे Adobe Acrobat Reader (com.adobe.reader) से खोलने का प्रयास करें
            opened_ext = False
            if final_path.lower().endswith('.pdf'):
                try:
                    adobe_intent = Intent(Intent.ACTION_VIEW)
                    adobe_intent.setDataAndType(content_uri, mime)
                    adobe_intent.setPackage("com.adobe.reader")
                    adobe_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    context.startActivity(adobe_intent)
                    opened_ext = True
                except Exception:
                    opened_ext = False

            # 5. यदि Adobe Reader न मिले, तो डिफ़ॉल्ट PDF/Excel व्यूअर खोलें
            if not opened_ext:
                try:
                    gen_intent = Intent(Intent.ACTION_VIEW)
                    gen_intent.setDataAndType(content_uri, mime)
                    gen_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    chooser = Intent.createChooser(gen_intent, "Open Report With")
                    chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    context.startActivity(chooser)
                    opened_ext = True
                except Exception:
                    opened_ext = False

            # 6. अंतिम विकल्प: इन-बिल्ट PDF व्यूअर
            if not opened_ext and final_path.lower().endswith('.pdf'):
                _show_android_internal_pdf_viewer(final_path)

    except Exception as e:
        print("File Open Log:", str(e))

def _show_android_internal_pdf_viewer(pdf_path):
    try:
        from jnius import autoclass
        from kivy.uix.popup import Popup
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.image import Image
        from kivy.uix.button import Button

        ParcelFileDescriptor = autoclass('android.os.ParcelFileDescriptor')
        PdfRenderer = autoclass('android.graphics.pdf.PdfRenderer')
        Bitmap = autoclass('android.graphics.Bitmap')
        BitmapConfig = autoclass('android.graphics.Bitmap$Config')
        FileOutputStream = autoclass('java.io.FileOutputStream')
        CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')
        File = autoclass('java.io.File')

        pfd = ParcelFileDescriptor.open(File(pdf_path), ParcelFileDescriptor.MODE_READ_ONLY)
        renderer = PdfRenderer(pfd)
        page_count = renderer.getPageCount()

        box = BoxLayout(orientation='vertical', padding=dp(8), spacing=dp(8))
        sc = ScrollView(do_scroll_x=False, do_scroll_y=True)
        pages_grid = GridLayout(cols=1, spacing=dp(8), size_hint_y=None)
        pages_grid.bind(minimum_height=pages_grid.setter('height'))

        for i in range(min(page_count, 10)):
            page = renderer.openPage(i)
            w = max(page.getWidth() * 2, 800)
            h = max(page.getHeight() * 2, 1100)
            bmp = Bitmap.createBitmap(w, h, BitmapConfig.valueOf(JString("ARGB_8888")))
            bmp.eraseColor(-1)
            page.render(bmp, None, None, 1)
            page.close()

            img_out = os.path.join(DATA_DIR, f"pdf_prev_{i}.png")
            fos = FileOutputStream(img_out)
            bmp.compress(CompressFormat.valueOf(JString("PNG")), 95, fos)
            fos.close()

            im = Image(source=img_out, size_hint_y=None, height=dp(480), allow_stretch=True, keep_ratio=True)
            im.reload()
            pages_grid.add_widget(im)

        renderer.close()
        pfd.close()

        sc.add_widget(pages_grid)
        box.add_widget(sc)
        btn_c = Button(text='CLOSE PDF', size_hint_y=None, height=dp(44), background_color=(0.75, 0.15, 0.15, 1), bold=True)
        box.add_widget(btn_c)
        pop = Popup(title=os.path.basename(pdf_path), content=box, size_hint=(0.96, 0.90))
        btn_c.bind(on_press=pop.dismiss)
        pop.open()
    except Exception as err:
        print("Internal PDF Viewer Error:", str(err))


LOGO_FILE = get_exe_safe_path('logo.png')
BASIC_FILE = get_exe_safe_path('basic.png')

def select_file_cross_platform(title_text, filters_list, on_file_selected_callback):
    if kivy_platform == 'win':
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk(); root.withdraw(); root.attributes("-topmost", True)
            fp = filedialog.askopenfilename(title=title_text, filetypes=filters_list)
            root.destroy()
            if fp:
                on_file_selected_callback(fp)
        except Exception as e:
            print("Windows Picker Error:", str(e))
    else:
        try:
            from jnius import autoclass
            from android import activity
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Intent = autoclass('android.content.Intent')

            f_str = str(filters_list).lower()
            has_docs = any(ext in f_str for ext in ['pdf', 'doc', 'xls', 'csv', 'document', 'notice'])
            is_only_image = (not has_docs) and any(ext in f_str for ext in ['jpg', 'png', 'jpeg', 'image'])

            if is_only_image:
                pick_intent = Intent(Intent.ACTION_PICK)
                pick_intent.setType("image/*")
            else:
                pick_intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
                pick_intent.addCategory(Intent.CATEGORY_OPENABLE)
                pick_intent.setType("*/*")

            def on_file_result(request_code, result_code, intent):
                if request_code == 9002:
                    activity.unbind(on_activity_result=on_file_result)
                    if result_code == -1 and intent is not None and intent.getData() is not None:
                        uri = intent.getData()
                        try:
                            resolver = PythonActivity.mActivity.getContentResolver()
                            mime_type = str(resolver.getType(uri) or "").lower()
                            input_stream = resolver.openInputStream(uri)

                            import random
                            temp_raw = os.path.join(DATA_DIR, f"raw_pick_{random.randint(10000,99999)}.bin")
                            with open(temp_raw, "wb") as f_out:
                                buf = bytearray(8192)
                                while True:
                                    n = input_stream.read(buf)
                                    if n <= 0: break
                                    f_out.write(bytes(buf[:n]))
                            input_stream.close()

                            # फ़ाइल के शुरुआती बाइट्स (Magic Bytes) और MIME टाइप से सटीक एक्सटेंशन पहचानें
                            with open(temp_raw, "rb") as f_chk:
                                magic = f_chk.read(8)

                            ext = ".jpg" if is_only_image else ".pdf"
                            uri_str = str(uri.toString()).lower()
                            if magic.startswith(b'%PDF') or "pdf" in mime_type or ".pdf" in uri_str:
                                ext = ".pdf"
                            elif magic.startswith(b'\x89PNG') or "png" in mime_type or ".png" in uri_str:
                                ext = ".png"
                            elif magic.startswith(b'\xff\xd8\xff') or "jpeg" in mime_type or "jpg" in mime_type or ".jpg" in uri_str or ".jpeg" in uri_str:
                                ext = ".jpg"
                            elif magic.startswith(b'PK') or "sheet" in mime_type or "excel" in mime_type or ".xlsx" in uri_str:
                                ext = ".xlsx"
                            elif ".xls" in uri_str:
                                ext = ".xls"
                            elif "csv" in mime_type or ".csv" in uri_str:
                                ext = ".csv"

                            raw_copy = os.path.join(DATA_DIR, f"picked_{random.randint(10000,99999)}{ext}")
                            os.replace(temp_raw, raw_copy)

                            if ext in ['.jpg', '.jpeg', '.png']:
                                comp_copy = os.path.join(DATA_DIR, f"comp_{random.randint(10000,99999)}.jpg")
                                final_file = compress_image_under_30kb(raw_copy, comp_copy, max_kb=28)
                            else:
                                final_file = raw_copy

                            Clock.schedule_once(lambda dt: on_file_selected_callback(final_file), 0.1)
                        except Exception as copy_err:
                            print("Uri Copy Error:", str(copy_err))

            activity.bind(on_activity_result=on_file_result)
            PythonActivity.mActivity.startActivityForResult(pick_intent, 9002)
        except Exception as e:
            print("Android Native Picker Error:", str(e))

# 🖼️ [MULTI-IMAGE PICKER]: Android और Windows पर गैलरी से एक साथ कई फ़ोटो चुनने का इंजन
def select_multiple_images_cross_platform(title_text, on_files_selected_callback):
    if kivy_platform == 'win':
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk(); root.withdraw(); root.attributes("-topmost", True)
            fps = filedialog.askopenfilenames(title=title_text, filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp")])
            root.destroy()
            if fps:
                on_files_selected_callback(list(fps))
        except Exception as e:
            print("Windows Multi Picker Error:", str(e))
    else:
        try:
            from jnius import autoclass
            from android import activity
            import random

            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Intent = autoclass('android.content.Intent')

            # Android 11+ में ACTION_OPEN_DOCUMENT सीधे गैलरी और फ़ाइलों में मल्टी-सेलेक्ट देता है
            pick_intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
            pick_intent.addCategory(Intent.CATEGORY_OPENABLE)
            pick_intent.setType("image/*")
            pick_intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, True)

            def _save_uri_to_temp(uri_obj, resolver_obj):
                try:
                    input_stream = resolver_obj.openInputStream(uri_obj)
                    if not input_stream:
                        return None
                    os.makedirs(DATA_DIR, exist_ok=True)
                    tmp_p = os.path.join(DATA_DIR, f"multi_img_{random.randint(100000, 999999)}.jpg")
                    with open(tmp_p, "wb") as f_out:
                        buf = bytearray(8192)
                        while True:
                            n = input_stream.read(buf)
                            if n <= 0:
                                break
                            f_out.write(bytes(buf[:n]))
                    input_stream.close()
                    return tmp_p
                except Exception as err:
                    print("Stream Copy Error:", str(err))
                    return None

            def on_multi_result(request_code, result_code, intent):
                if request_code == 9005:
                    try:
                        activity.unbind(on_activity_result=on_multi_result)
                    except Exception:
                        pass
                    if result_code == -1 and intent is not None:
                        resolver = PythonActivity.mActivity.getContentResolver()
                        collected_paths = []

                        # केस 1: एक से अधिक फ़ोटो चुने गए (ClipData)
                        clip_data = intent.getClipData()
                        if clip_data is not None:
                            count = clip_data.getItemCount()
                            for i in range(count):
                                item_uri = clip_data.getItemAt(i).getUri()
                                saved_f = _save_uri_to_temp(item_uri, resolver)
                                if saved_f:
                                    collected_paths.append(saved_f)
                        # केस 2: केवल 1 फ़ोटो चुना गया (getData)
                        elif intent.getData() is not None:
                            saved_f = _save_uri_to_temp(intent.getData(), resolver)
                            if saved_f:
                                collected_paths.append(saved_f)

                        if collected_paths:
                            Clock.schedule_once(lambda dt: on_files_selected_callback(collected_paths), 0.15)

            # पुराने लिसनर को साफ़ करके नया बाइंड करें
            try:
                activity.unbind(on_activity_result=on_multi_result)
            except Exception:
                pass
            activity.bind(on_activity_result=on_multi_result)
            PythonActivity.mActivity.startActivityForResult(pick_intent, 9005)
        except Exception as e:
            print("Android Multi Picker Error:", str(e))

import os
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from kivy.core.text import LabelBase

# विंडोज़ और Android दोनों के लिए सुरक्षित हिंदी-इंग्लिश फ़ॉन्ट इंजन (PDF + Kivy UI दोनों के लिए)
MY_PROJECT_FONT = 'Helvetica-Bold'
_pdf_hindi_path = ""

if kivy_platform == 'win':
    for _fp in [
        get_exe_safe_path('Nirmala.ttf'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'Nirmala.ttf'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'mangal.ttf')
    ]:
        if os.path.exists(_fp):
            _pdf_hindi_path = _fp
            break
else:
    for _fp in [
        get_exe_safe_path('Nirmala.ttf'),
        '/system/fonts/NotoSansDevanagari-VF.ttf',
        '/system/fonts/NotoSansDevanagari-Regular.ttf',
        '/system/fonts/NotoSansDevanagariUI-Regular.ttf',
        '/system/fonts/DroidSansDevanagari.ttf'
    ]:
        if os.path.exists(_fp):
            _pdf_hindi_path = _fp
            break

if _pdf_hindi_path:
    # 1. PDF (ReportLab) के लिए हिंदी फ़ॉन्ट रजिस्टर करना
    try:
        pdfmetrics.registerFont(TTFont('NirmalaHindi', _pdf_hindi_path))
        pdfmetrics.registerFont(TTFont('NirmalaHindi-Bold', _pdf_hindi_path))
        registerFontFamily(
            'NirmalaHindi',
            normal='NirmalaHindi',
            bold='NirmalaHindi-Bold',
            italic='NirmalaHindi',
            boldItalic='NirmalaHindi-Bold'
        )
        MY_PROJECT_FONT = 'NirmalaHindi'
    except Exception as _f_err:
        print("PDF Hindi Font Error:", str(_f_err))
        MY_PROJECT_FONT = 'Helvetica-Bold'

    # 2. पूरी Kivy ऐप के लिए असली Regular + Bold फ़ॉन्ट रजिस्टर करना
    _bold_hindi_path = _pdf_hindi_path
    for _bp in [
        get_exe_safe_path('NirmalaB.ttf'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'NirmalaB.ttf'),
        '/system/fonts/NotoSansDevanagari-Bold.ttf'
    ]:
        if os.path.exists(_bp):
            _bold_hindi_path = _bp
            break

    try:
        LabelBase.register(
            name='Roboto',
            fn_regular=_pdf_hindi_path,
            fn_bold=_bold_hindi_path,
            fn_italic=_pdf_hindi_path,
            fn_bolditalic=_bold_hindi_path
        )
    except Exception as _kv_err:
        print("Kivy UI Hindi Font Error:", str(_kv_err))
# 🇮🇳 [GLOBAL DEVANAGARI PDF RENDERER]: Windows और Android दोनों पर 100% सटीक हिंदी संयुक्त अक्षर
def render_hindi_pdf(hindi_text, font_px=24, color_rgba=(0, 0, 0, 1), is_bold=True, align_mode='CENTER', max_w_pt=540, cleanup_list=None):
    import tempfile
    from reportlab.platypus import Image as RLImage
    tmp_png = tempfile.NamedTemporaryFile(delete=False, suffix='.png').name
    if isinstance(cleanup_list, list):
        cleanup_list.append(tmp_png)

    txt_s = str(hindi_text)
    r_c = int(color_rgba[0] * 255)
    g_c = int(color_rgba[1] * 255)
    b_c = int(color_rgba[2] * 255)

    if kivy_platform == 'win':
        import ctypes
        from ctypes import wintypes
        from PIL import Image as PILImage

        gdi32 = ctypes.windll.gdi32
        user32 = ctypes.windll.user32
        hdc_screen = user32.GetDC(0)
        hdc = gdi32.CreateCompatibleDC(hdc_screen)

        hfont = gdi32.CreateFontW(
            -int(font_px * 1.35), 0, 0, 0,
            700 if is_bold else 400,
            0, 0, 0, 1, 0, 0, 5, 0, "Nirmala UI"
        )
        old_font = gdi32.SelectObject(hdc, hfont)

        rect = wintypes.RECT(0, 0, 2400, 300)
        user32.DrawTextW(hdc, txt_s, len(txt_s), ctypes.byref(rect), 0x00000400 | 0x00000020)
        w_px = max(rect.right + 12, 20)
        h_px = max(rect.bottom + 8, 20)

        class BITMAPINFOHEADER(ctypes.Structure):
            _fields_ = [
                ('biSize', wintypes.DWORD), ('biWidth', wintypes.LONG), ('biHeight', wintypes.LONG),
                ('biPlanes', wintypes.WORD), ('biBitCount', wintypes.WORD), ('biCompression', wintypes.DWORD),
                ('biSizeImage', wintypes.DWORD), ('biXPelsPerMeter', wintypes.LONG), ('biYPelsPerMeter', wintypes.LONG),
                ('biClrUsed', wintypes.DWORD), ('biClrImportant', wintypes.DWORD)
            ]

        bmi = BITMAPINFOHEADER()
        bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.biWidth = w_px
        bmi.biHeight = -h_px
        bmi.biPlanes = 1
        bmi.biBitCount = 32

        bits = ctypes.c_void_p()
        hbmp = gdi32.CreateDIBSection(hdc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
        old_bmp = gdi32.SelectObject(hdc, hbmp)

        is_white_txt = (r_c > 200 and g_c > 200 and b_c > 200)
        bg_brush = gdi32.CreateSolidBrush(0x000000 if is_white_txt else 0xFFFFFF)
        fill_r = wintypes.RECT(0, 0, w_px, h_px)
        user32.FillRect(hdc, ctypes.byref(fill_r), bg_brush)
        gdi32.DeleteObject(bg_brush)

        gdi32.SetBkMode(hdc, 1)
        gdi32.SetTextColor(hdc, (b_c << 16) | (g_c << 8) | r_c)
        draw_r = wintypes.RECT(4, 2, w_px - 4, h_px - 2)
        user32.DrawTextW(hdc, txt_s, len(txt_s), ctypes.byref(draw_r), 0x00000020)

        raw_buf = ctypes.string_at(bits, w_px * h_px * 4)
        im = PILImage.frombuffer('RGBA', (w_px, h_px), raw_buf, 'raw', 'BGRA', 0, 1).copy()
        px = im.load()
        for y_i in range(h_px):
            for x_i in range(w_px):
                pr, pg, pb, _ = px[x_i, y_i]
                if is_white_txt:
                    alpha = max(pr, pg, pb)
                    px[x_i, y_i] = (255, 255, 255, alpha)
                else:
                    alpha = 255 - min(pr, pg, pb)
                    px[x_i, y_i] = (r_c, g_c, b_c, alpha)

        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        im.save(tmp_png, 'PNG')

        gdi32.SelectObject(hdc, old_bmp)
        gdi32.DeleteObject(hbmp)
        gdi32.SelectObject(hdc, old_font)
        gdi32.DeleteObject(hfont)
        gdi32.DeleteDC(hdc)
        user32.ReleaseDC(0, hdc_screen)

        w_pt = im.width * 0.34
        h_pt = im.height * 0.34
    
    else:
        import ctypes
        from jnius import autoclass
        JString = autoclass('java.lang.String')
        Paint = autoclass('android.graphics.Paint')
        Bitmap = autoclass('android.graphics.Bitmap')
        BitmapConfig = autoclass('android.graphics.Bitmap$Config')
        Canvas = autoclass('android.graphics.Canvas')
        CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')
        ByteArrayOutputStream = autoclass('java.io.ByteArrayOutputStream')

        j_txt = JString(str(txt_s))
        paint = Paint()
        paint.setAntiAlias(True)
        paint.setFakeBoldText(bool(is_bold))
        paint.setTextSize(float(font_px * 1.4))
        argb_val = ctypes.c_int32((255 << 24) | (int(r_c) << 16) | (int(g_c) << 8) | int(b_c)).value
        paint.setColor(argb_val)

        w_px = max(int(paint.measureText(j_txt, 0, j_txt.length())) + 16, 20)
        fm = paint.getFontMetrics()
        h_px = max(int(fm.descent - fm.ascent) + 12, 20)

        cfg_argb = BitmapConfig.valueOf(JString("ARGB_8888"))
        fmt_png = CompressFormat.valueOf(JString("PNG"))

        bmp = Bitmap.createBitmap(int(w_px), int(h_px), cfg_argb)
        bmp.eraseColor(0)
        cvs = Canvas(bmp)
        cvs.drawText(j_txt, 0, j_txt.length(), 8.0, float(-fm.ascent + 4.0), paint)

        baos = ByteArrayOutputStream()
        bmp.compress(fmt_png, 100, baos)
        png_bytes = bytes(baos.toByteArray())
        baos.close()
        bmp.recycle()

        with open(tmp_png, 'wb') as f_png:
            f_png.write(png_bytes)

        w_pt = w_px * 0.34
        h_pt = h_px * 0.34

    if w_pt > max_w_pt:
        scale_f = max_w_pt / w_pt
        w_pt = max_w_pt
        h_pt = h_pt * scale_f
    img = RLImage(tmp_png, width=w_pt, height=h_pt)
    img.hAlign = align_mode
    return img
# =========================================================================
from datetime import datetime
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.core.window import Window
from kivy.uix.popup import Popup
from kivy.graphics import Color, Rectangle, Line
from kivy.uix.image import Image
from kivy.uix.spinner import Spinner
from kivy.clock import Clock
import os
import shutil
# 👑 [हल्का Excel इंजन - बिना भारी Pandas के मोबाइल ऐप चलाने के लिए]
try:
    import pandas as pd
except ImportError:
    import openpyxl
    import csv

    class SimpleSeries:
        def __init__(self, data):
            self.data = list(data)
        @property
        def empty(self):
            return len(self.data) == 0
        def __len__(self):
            return len(self.data)
        def astype(self, t):
            return SimpleSeries([str(x) if x is not None else "" for x in self.data])
        @property
        def str(self):
            return self
        def strip(self):
            return SimpleSeries([str(x).strip() for x in self.data])
        def lower(self):
            return SimpleSeries([str(x).lower() for x in self.data])
        def upper(self):
            return SimpleSeries([str(x).upper() for x in self.data])
        def replace(self, old, new, regex=False, case=True):
            import re
            res = []
            for x in self.data:
                s = str(x)
                if regex:
                    s = re.sub(old, new, s, flags=0 if case else re.IGNORECASE)
                else:
                    s = s.replace(old, new) if case else re.sub(re.escape(old), new, s, flags=re.IGNORECASE)
                res.append(s)
            return SimpleSeries(res)
        def isin(self, values):
            vals = set(values)
            return [x in vals for x in self.data]
        def __ne__(self, other):
            return [x != other for x in self.data]
        def __eq__(self, other):
            return [x == other for x in self.data]
        def __iter__(self):
            return iter(self.data)
        def __getitem__(self, idx):
            return self.data[idx]

    class SimpleDataFrame:
        def __init__(self, rows=None, columns=None):
            if isinstance(rows, dict):
                self.columns = list(rows.keys())
                length = max((len(v) for v in rows.values()), default=0)
                self._rows = [{k: rows[k][i] if i < len(rows[k]) else "" for k in self.columns} for i in range(length)]
            else:
                self._rows = list(rows) if rows else []
                self.columns = list(columns) if columns else (list(self._rows[0].keys()) if self._rows else [])

        @property
        def empty(self):
            return len(self._rows) == 0

        @property
        def index(self):
            return list(range(len(self._rows)))

        def __len__(self):
            return len(self._rows)

        def __getitem__(self, key):
            if isinstance(key, list):
                if all(isinstance(k, bool) for k in key):
                    return SimpleDataFrame([r for r, flag in zip(self._rows, key) if flag], columns=self.columns)
                return SimpleDataFrame([{c: r.get(c, "") for c in key} for r in self._rows], columns=key)
            return SimpleSeries([r.get(key, "") for r in self._rows])

        def __setitem__(self, key, val):
            if key not in self.columns:
                self.columns.append(key)
            if isinstance(val, (list, SimpleSeries)):
                for r, v in zip(self._rows, val):
                    r[key] = v
            else:
                for r in self._rows:
                    r[key] = val

        def iterrows(self):
            for idx, r in enumerate(self._rows):
                yield idx, r

        def dropna(self, subset=None):
            if not subset:
                return self
            filtered = [r for r in self._rows if all(str(r.get(c, "")).strip() not in ["", "None", "nan"] for c in subset)]
            return SimpleDataFrame(filtered, columns=self.columns)

        def drop_duplicates(self, subset=None, keep='last', inplace=False):
            seen = {}
            for i, r in enumerate(self._rows):
                k = tuple(r.get(c, "") for c in subset) if subset else tuple(r.items())
                if keep == 'last' or k not in seen:
                    seen[k] = r
            res = list(seen.values())
            if inplace:
                self._rows = res
            else:
                return SimpleDataFrame(res, columns=self.columns)

        def drop_columns(self, cols):
            for c in cols:
                if c in self.columns: self.columns.remove(c)
                for r in self._rows: r.pop(c, None)

        def drop(self, labels=None, columns=None, inplace=False):
            if columns:
                if inplace:
                    self.drop_columns(columns)
                    return None
                df_c = self.copy()
                df_c.drop_columns(columns)
                return df_c
            if isinstance(labels, int):
                labels = [labels]
            idx_set = set(labels) if labels is not None else set()
            return SimpleDataFrame([r for i, r in enumerate(self._rows) if i not in idx_set], columns=self.columns)

        def copy(self):
            return SimpleDataFrame([dict(r) for r in self._rows], columns=list(self.columns))

        def astype(self, t):
            return SimpleDataFrame([{k: str(v) if v is not None else "" for k, v in r.items()} for r in self._rows], columns=self.columns)

        def replace(self, old, new):
            return SimpleDataFrame([{k: (new if v == old else v) for k, v in r.items()} for r in self._rows], columns=self.columns)

        def to_excel(self, filepath, index=False):
            wb = openpyxl.Workbook()
            ws = wb.active
            if self.columns:
                ws.append(self.columns)
                for r in self._rows:
                    ws.append([r.get(c, "") for c in self.columns])
            wb.save(filepath)

    class SimplePandas:
        DataFrame = SimpleDataFrame
        @staticmethod
        def notna(val):
            return val is not None and str(val).strip().lower() not in ["", "nan", "none"]
        @staticmethod
        def read_excel(filepath, dtype=str, skiprows=0):
            wb = openpyxl.load_workbook(filepath, data_only=True)
            ws = wb.active
            all_rows = list(ws.iter_rows(values_only=True))
            if len(all_rows) <= skiprows:
                return SimpleDataFrame()
            headers = [str(h).strip() if h is not None else f"Col_{i}" for i, h in enumerate(all_rows[skiprows])]
            data_rows = []
            for row in all_rows[skiprows + 1:]:
                if all(cell is None for cell in row): continue
                r_dict = {headers[i]: (str(row[i]).strip() if row[i] is not None else "") for i in range(len(headers)) if i < len(row)}
                data_rows.append(r_dict)
            return SimpleDataFrame(data_rows, columns=headers)
        @staticmethod
        def read_csv(filepath, dtype=str, skiprows=0):
            with open(filepath, mode='r', encoding='utf-8-sig', errors='ignore') as f:
                reader = list(csv.reader(f))
            if len(reader) <= skiprows:
                return SimpleDataFrame()
            headers = [str(h).strip() for h in reader[skiprows]]
            data_rows = []
            for row in reader[skiprows + 1:]:
                if not row: continue
                r_dict = {headers[i]: (str(row[i]).strip() if i < len(row) else "") for i in range(len(headers))}
                data_rows.append(r_dict)
            return SimpleDataFrame(data_rows, columns=headers)
        @staticmethod
        def concat(dfs, ignore_index=True):
            all_cols = []
            all_rows = []
            for d in dfs:
                for c in d.columns:
                    if c not in all_cols: all_cols.append(c)
                for r in d._rows:
                    all_rows.append(dict(r))
            return SimpleDataFrame(all_rows, columns=all_cols)

    pd = SimplePandas()

PHOTO_DIR = 'student_photos'
os.makedirs(PHOTO_DIR, exist_ok=True)

STAFF_PHOTO_DIR = 'staff_photos'
os.makedirs(STAFF_PHOTO_DIR, exist_ok=True)

COOK_PHOTO_DIR = 'Cook_Photos'
os.makedirs(COOK_PHOTO_DIR, exist_ok=True)

SMC_PHOTO_DIR = 'SMC_Photos'
os.makedirs(SMC_PHOTO_DIR, exist_ok=True)
try:
    import openpyxl
except ImportError:
    import openpyxl

EXCEL_FILE = 'Student_Database.xlsx'
MARKS_FILE = 'Marks_Database.xlsx'
ATTENDANCE_FILE = 'Attendance_Database.xlsx'
LOGO_FILE = get_exe_safe_path('logo.png')
def validate_verhoeff(num_str):
    try:
        if not num_str.isdigit() or len(num_str) != 12: return False
        digits = [int(x) for x in num_str]
        odd_sum = sum(digits[-1::-2])
        even_sum = sum([sum(divmod(2 * x, 10)) for x in digits[-2::-2]])
        return (odd_sum + even_sum) % 10 == 0
    except: return False
def number_to_words(n):
    ones = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteenth", "Seventeenth", "Eighteenth", "Nineteenth"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
    if n < 20: return ones[n]
    if n < 100: return tens[n // 10] + (" " + ones[n % 10] if n % 10 != 0 else "")
    if n < 1000: return ones[n // 100] + " Hundred" + (" and " + number_to_words(n % 100) if n % 100 != 0 else "")
    return str(n)

def date_to_words_eng(date_str):
    try:
        clean_date = date_str.replace('-', '').replace('/', '').replace('.', '').strip()
        if len(clean_date) == 8:
            day = int(clean_date[0:2])
            month = int(clean_date[2:4])
            year = int(clean_date[4:8])
        else: return ""
        days_ord = {1: "First", 2: "Second", 3: "Third", 4: "Fourth", 5: "Fifth", 6: "Sixth", 7: "Seventh", 8: "Eighth", 9: "Ninth", 10: "Tenth", 11: "Eleventh", 12: "Twelfth", 13: "Thirteenth", 14: "Fourteenth", 15: "Fifteenth", 16: "Sixteenth", 17: "Seventeenth", 18: "Eighteenth", 19: "Nineteenth", 20: "Twentieth", 21: "Twenty First", 22: "Twenty Second", 23: "Twenty Third", 24: "Twenty Fourth", 25: "Twenty Fifth", 26: "Twenty Sixth", 27: "Twenty Seventh", 28: "Twenty Eighth", 29: "Twenty Ninth", 30: "Thirtieth", 31: "Thirty First"}
        standard_months = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        m_name = standard_months[month]
        d_word = days_ord.get(day, "")
        y_word = "Two Thousand " + number_to_words(year - 2000) if year >= 2000 else number_to_words(year // 100) + " Hundred " + number_to_words(year % 100)
        return f"{d_word} {m_name} {y_word}" if d_word and m_name else ""
    except: return ""

# 📅 [यूनिवर्सल डेट फ़ॉर्मेटर]: 2022-01-04 00:00:00 या किसी भी फॉर्मेट को शुद्ध DD-MM-YYYY बनाना
def format_date_dd_mm_yyyy(raw_val):
    try:
        s = str(raw_val).strip().split(' ')[0] # ' 00:00:00' को पूरी तरह हटाना
        if not s or s.lower() in ['nan', 'none', '---', '']:
            return ""
        for sep in ['/', '-', '.']:
            if sep in s:
                parts = s.split(sep)
                if len(parts) == 3:
                    # यदि Excel से YYYY-MM-DD आया है (जैसे 2022-01-04 या 2016-05-02)
                    if len(parts[0]) == 4:
                        y, p1, p2 = parts[0], int(parts[1]), int(parts[2])
                        # यदि पहला अंक 12 से छोटा है और दूसरा भी 12 या उससे कम है (जैसे 01-04), 
                        # और यह प्रवेश तिथि है जहाँ माह 04 से 10 के बीच होता है, तो DD और MM को सही करना
                        if p1 <= 3 and 4 <= p2 <= 10:
                            d_str, m_str = f"{p1:02d}", f"{p2:02d}"
                        else:
                            m_str, d_str = f"{p1:02d}", f"{p2:02d}"
                        return f"{d_str}-{m_str}-{y}"
                    else:
                        d_str = parts[0].zfill(2)
                        m_str = parts[1].zfill(2)
                        y_str = parts[2].zfill(4)
                        return f"{d_str}-{m_str}-{y_str}"
        digits = ''.join(filter(str.isdigit, s))
        if len(digits) == 8:
            return f"{digits[0:2]}-{digits[2:4]}-{digits[4:8]}"
        elif len(digits) == 7:
            return f"0{digits[0]}-{digits[1:3]}-{digits[3:7]}"
        return s
    except:
        return str(raw_val).strip()

# 👑 [अकादमिक सत्र एवं ऑटो-प्रमोशन इंजन - Session 1 April to 31 March]
def get_academic_session_start_year(date_str):
    clean_dt = format_date_dd_mm_yyyy(date_str) # पहले तारीख को शुद्ध DD-MM-YYYY बनाएँ
    try:
        parts = clean_dt.split('-')
        if len(parts) == 3:
            d, m, y = int(parts[0]), int(parts[1]), int(parts[2])
            # चूँकि परिषदीय विद्यालयों में प्रवेश अप्रैल (4) से शुरू होता है
            return y if m >= 4 else y - 1
    except:
        pass
    return 2026

def calculate_promoted_class_history(adm_date, adm_class_str, max_school_class=5, target_session_start=2026):
    import re
    m = re.search(r'(\d+)', str(adm_class_str))
    start_cls = int(m.group(1)) if m else 1
    adm_start_yr = get_academic_session_start_year(adm_date)
    
    history_dict = {}
    current_cls_label = f"Class {start_cls}"
    
    # 01-04-2022 (सत्र 2022-23) में Class 1:
    # 2022 -> Class 1, 2023 -> Class 2, 2024 -> Class 3, 2025 -> Class 4, 2026 -> Class 5
    for yr in range(adm_start_yr, target_session_start + 1):
        sess_label = f"SESSION_{yr}_{yr+1}"
        diff = yr - adm_start_yr
        calc_cls = start_cls + diff
        
        if calc_cls <= max_school_class:
            cls_name = f"Class {calc_cls}"
            history_dict[sess_label] = cls_name
            current_cls_label = cls_name
        else:
            history_dict[sess_label] = f"Passed Out (Class {max_school_class})"
            current_cls_label = f"Passed Out (Class {max_school_class})"
            
    return current_cls_label, history_dict

class CustomText(TextInput):
    def __init__(self, max_chars=None, only_digits=False, **kwargs):
        self.max_chars = max_chars
        self.only_digits = only_digits
        if kivy_platform != 'win':
            kwargs['font_size'] = sp(14)
            kwargs['padding'] = [dp(8), dp(8), dp(8), dp(8)]
            if kwargs.get('size_hint_y') is None:
                kwargs['height'] = dp(42)
        super().__init__(**kwargs)
        self.write_tab = False
        with self.canvas.after:
            self.focus_color = Color(0, 0, 0, 0)
            self.focus_line = Line(rectangle=(self.x, self.y, self.width, self.height), width=2)
        self.bind(pos=self._up_rect, size=self._update_size)
    def _up_rect(self, instance, value): self.focus_line.rectangle = (instance.x, instance.y, instance.width, instance.height)
    def _update_size(self, instance, value): self.focus_line.rectangle = (instance.x, instance.y, instance.width, instance.height)
    def insert_text(self, substring, from_undo=False):
        if self.only_digits and not substring.isdigit(): return
        if self.max_chars and (len(self.text) + len(substring) > self.max_chars): return
        return super().insert_text(substring, from_undo=from_undo)
    def set_visual_focus(self, is_active):
        if is_active:
            self.focus_color.rgba = (0, 0.7, 0.2, 1); self.focus = True
        else:
            self.focus_color.rgba = (0, 0, 0, 0); self.focus = False
            
class CustomSpinner(Spinner):
    def __init__(self, **kwargs):
        if kivy_platform != 'win':
            kwargs['font_size'] = sp(13)
            if kwargs.get('size_hint_y') is None:
                kwargs['height'] = dp(42)
        super().__init__(**kwargs)
        with self.canvas.after:
            self.focus_color = Color(0, 0, 0, 0)
            self.focus_line = Line(rectangle=(self.x, self.y, self.width, self.height), width=2)
        self.bind(pos=self._up_rect, size=self._update_size)
    def _up_rect(self, instance, value): self.focus_line.rectangle = (instance.x, instance.y, instance.width, instance.height)
    def _update_size(self, instance, value): self.focus_line.rectangle = (instance.x, instance.y, instance.width, instance.height)
    def set_visual_focus(self, is_active):
        self.focus = False
        if is_active: self.focus_color.rgba = (0, 0.7, 0.2, 1)
        else: self.focus_color.rgba = (0, 0, 0, 0)

class CustomButton(Button):
    def __init__(self, **kwargs):
        if kivy_platform != 'win':
            kwargs['font_size'] = sp(12)
            kwargs['halign'] = 'center'
            kwargs['valign'] = 'middle'
            if kwargs.get('size_hint_y') is None:
                kwargs['height'] = dp(42)
        super().__init__(**kwargs)
        if kivy_platform != 'win':
            self.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(6), None)))
        with self.canvas.after:
            self.focus_color = Color(0, 0, 0, 0)
            self.focus_line = Line(rectangle=(self.x, self.y, self.width, self.height), width=2)
        self.bind(pos=self._up_rect, size=self._update_size)
    def _up_rect(self, instance, value): self.focus_line.rectangle = (instance.x, instance.y, instance.width, instance.height)
    def _update_size(self, instance, value): self.focus_line.rectangle = (instance.x, instance.y, instance.width, instance.height)
    def set_visual_focus(self, is_active):
        if is_active: self.focus_color.rgba = (0, 0.7, 0.2, 1)
        else: self.focus_color.rgba = (0, 0, 0, 0)

class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        is_mob = (kivy_platform != 'win')
        self.USERS_FILE = 'Users_Database.xlsx'
        self.UDISE_CACHE_FILE = 'UDISE_Master.xlsx'
        self.USER_PHOTO_DIR = 'User_Photos'
        os.makedirs(self.USER_PHOTO_DIR, exist_ok=True)
        self.login_direct_photo_path = ""

        main = BoxLayout(orientation='vertical', padding=dp(12) if is_mob else 20)
        with main.canvas.before:
            Color(0.93, 0.94, 0.96, 1)
            self.bg = Rectangle(size=Window.size, pos=main.pos)
        main.bind(size=lambda ins, val: setattr(self.bg, 'size', ins.size), pos=lambda ins, val: setattr(self.bg, 'pos', main.pos))

        if is_mob:
            card = BoxLayout(orientation='vertical', padding=(dp(18), dp(16)), spacing=dp(8), size_hint=(0.96, 0.97), pos_hint={'center_x': 0.5, 'center_y': 0.5})
        else:
            card = BoxLayout(orientation='vertical', padding=(40, 20, 40, 20), spacing=9, size_hint=(None, None), size=(510, 680), pos_hint={'center_x': 0.5, 'center_y': 0.5})
        with card.canvas.before:
            Color(1, 1, 1, 1)
            self.cd = Rectangle(size=card.size, pos=card.pos)
        card.bind(size=lambda ins, val: setattr(self.cd, 'size', ins.size), pos=lambda ins, val: setattr(self.cd, 'pos', ins.pos))

        top_avatar_row = BoxLayout(orientation='horizontal', size_hint=(None, None), size=(dp(150), dp(96)) if is_mob else (165, 108), spacing=dp(8), pos_hint={'center_x': 0.5})
        default_logo = get_exe_safe_path('logo.png')
        self.login_user_photo = Image(source=default_logo if os.path.exists(default_logo) else '', size_hint=(None, None), size=(dp(88), dp(94)) if is_mob else (98, 105), allow_stretch=True, keep_ratio=False)
        top_avatar_row.add_widget(self.login_user_photo)

        mini_cam_box = BoxLayout(orientation='vertical', size_hint=(None, None), size=(dp(52), dp(94)) if is_mob else (56, 105), spacing=dp(4), padding=(0, dp(8)))
        btn_mini_cam = Button(text='CAM', font_size=sp(10.5) if is_mob else 10, bold=True, background_color=(0.05, 0.45, 0.7, 1))
        btn_mini_gal = Button(text='GAL', font_size=sp(10.5) if is_mob else 10, bold=True, background_color=(0.2, 0.25, 0.3, 1))
        mini_cam_box.add_widget(btn_mini_cam); mini_cam_box.add_widget(btn_mini_gal)
        top_avatar_row.add_widget(mini_cam_box)
        card.add_widget(top_avatar_row)

        self.lbl_welcome_user = Label(text='PRIMARY SCHOOL PANAUTA', font_size=sp(19) if is_mob else 22, bold=True, color=(0.02, 0.4, 0.15, 1), size_hint_y=None, height=dp(26) if is_mob else 28, halign='center')
        self.lbl_school_sub = Label(text='School ERP & Management Portal', font_size=sp(12.5) if is_mob else 13.5, bold=True, color=(0.25, 0.35, 0.3, 1), size_hint_y=None, height=dp(20) if is_mob else 22, halign='center')
        card.add_widget(self.lbl_welcome_user); card.add_widget(self.lbl_school_sub)

        card.add_widget(Label(text='Mobile Number (or Admin ID)', font_size=sp(14) if is_mob else 13.5, bold=True, color=(0, 0, 0, 1), size_hint_y=None, height=dp(22) if is_mob else 22, halign='left'))
        self.username = TextInput(multiline=False, size_hint_y=None, height=dp(44) if is_mob else 40, hint_text='Enter 10-digit Mobile No.', font_size=sp(15) if is_mob else 15, padding=[dp(10), dp(10)], background_color=(0.95, 0.97, 0.95, 1))
        card.add_widget(self.username)

        card.add_widget(Label(text='Password', font_size=sp(14) if is_mob else 13.5, bold=True, color=(0, 0, 0, 1), size_hint_y=None, height=dp(22) if is_mob else 22, halign='left'))
        self.password = TextInput(password=True, multiline=False, size_hint_y=None, height=dp(44) if is_mob else 40, hint_text='Enter Password', font_size=sp(15) if is_mob else 15, padding=[dp(10), dp(10)], background_color=(0.95, 0.97, 0.95, 1))
        card.add_widget(self.password)
        def on_login_mobile_change(inst, val):
            mb = val.strip()
            if len(mb) == 10 and os.path.exists(self.USERS_FILE):
                try:
                    df_u = pd.read_excel(self.USERS_FILE, dtype=str)
                    for _, r in df_u.iterrows():
                        if str(r.get('Mobile', '')).strip().replace('.0', '') == mb:
                            u_nm = str(r.get('Name', '')).strip()
                            u_pic = str(r.get('Photo', '')).strip()
                            if u_nm and u_nm.lower() != 'nan': self.lbl_welcome_user.text = f"WELCOME, {u_nm}"
                            if u_pic and u_pic.lower() != 'nan' and os.path.exists(u_pic):
                                self.login_user_photo.source = u_pic; self.login_user_photo.reload()
                            return
                except Exception: pass
            if not self.login_direct_photo_path:
                self.lbl_welcome_user.text = 'PRIMARY SCHOOL PANAUTA'
                if os.path.exists(default_logo):
                    self.login_user_photo.source = default_logo; self.login_user_photo.reload()

        self.username.bind(text=on_login_mobile_change)

        def _set_login_photo(fp):
            if fp and os.path.exists(fp):
                mb = self.username.text.strip() or "quick_user"
                dest_p = os.path.abspath(os.path.join(self.USER_PHOTO_DIR, f"user_{mb}.jpg"))
                comp_p = compress_image_under_30kb(fp, dest_p, max_kb=28)
                self.login_direct_photo_path = comp_p
                self.login_user_photo.source = comp_p; self.login_user_photo.reload()
                if len(mb) == 10 and os.path.exists(self.USERS_FILE):
                    try:
                        df_u = pd.read_excel(self.USERS_FILE, dtype=str)
                        rows_u = []
                        for _, r in df_u.iterrows():
                            rd = dict(r)
                            if str(rd.get('Mobile', '')).strip().replace('.0', '') == mb: rd['Photo'] = comp_p
                            rows_u.append(rd)
                        pd.DataFrame(rows_u, columns=df_u.columns).to_excel(self.USERS_FILE, index=False)
                    except Exception: pass

        btn_mini_cam.bind(on_press=lambda x: select_file_cross_platform("Select Photo", [("Images", "*.png *.jpg *.jpeg")], _set_login_photo) if kivy_platform == 'win' else capture_mobile_camera_safe(os.path.abspath(os.path.join(self.USER_PHOTO_DIR, f"user_{self.username.text.strip() or 'quick'}.jpg")), _set_login_photo, self._msg_popup))
        btn_mini_gal.bind(on_press=lambda x: select_file_cross_platform("Select Photo", [("Images", "*.png *.jpg *.jpeg")], _set_login_photo))

        btns = BoxLayout(spacing=dp(10) if is_mob else 12, size_hint_y=None, height=dp(46) if is_mob else 44)
        b1 = Button(text='Sign In (Password)', background_color=(0.05, 0.55, 0.25, 1), font_size=sp(14) if is_mob else 14, bold=True)
        b1.bind(on_press=self.validate)
        b_otp = Button(text='Login via OTP', background_color=(0.04, 0.45, 0.52, 1), font_size=sp(14) if is_mob else 14, bold=True)
        b_otp.bind(on_press=self.open_otp_login_popup)
        btns.add_widget(b1); btns.add_widget(b_otp)
        card.add_widget(btns)

        auth_links = BoxLayout(spacing=dp(8) if is_mob else 10, size_hint_y=None, height=dp(42) if is_mob else 40)
        btn_signup = Button(text='Sign Up', background_color=(0.08, 0.35, 0.68, 1), font_size=sp(13) if is_mob else 13, bold=True)
        btn_signup.bind(on_press=self.open_signup_popup)
        btn_forgot = Button(text='Forgot Password?', background_color=(0.82, 0.45, 0.05, 1), font_size=sp(13) if is_mob else 13, bold=True)
        btn_forgot.bind(on_press=self.open_forgot_password_popup)
        b2 = Button(text='Exit', size_hint_x=0.55, background_color=(0.75, 0.15, 0.15, 1), font_size=sp(13) if is_mob else 13, bold=True)
        b2.bind(on_press=App.get_running_app().stop)
        auth_links.add_widget(btn_signup); auth_links.add_widget(btn_forgot); auth_links.add_widget(b2)
        card.add_widget(auth_links)

        footer_credit_lbl = Label(text="Designed & Developed by: Mr. Pappu Singh (A.T.)\nPrimary School Panauta, Wazirganj (Budaun) | Mob: 9458500800", font_size=sp(11.5) if is_mob else 12, color=(0.05, 0.2, 0.45, 1), halign='center', valign='middle', size_hint_y=None, height=dp(44) if is_mob else 45)
        footer_credit_lbl.bind(size=footer_credit_lbl.setter('text_size'))
        card.add_widget(footer_credit_lbl)

        main.add_widget(card)
        if not is_mob: main.add_widget(BoxLayout())
        self.add_widget(main)

    def _msg_popup(self, title, msg):
        is_mob = (kivy_platform != 'win')
        pl = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 18, spacing=dp(12))
        lbl = Label(text=str(msg), halign='center', valign='middle', color=(1, 1, 1, 1), font_size=sp(14) if is_mob else 14)
        lbl.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(10), None)))
        pl.add_widget(lbl)
        cb = Button(text='OK', size_hint_y=None, height=dp(42) if is_mob else 38, background_color=(0.05, 0.55, 0.25, 1), bold=True)
        pl.add_widget(cb)
        pop = Popup(title=str(title), content=pl, size_hint=(0.90, 0.36) if is_mob else (0.45, 0.32), background='', background_color=(0.14, 0.14, 0.14, 0.98))
        cb.bind(on_press=pop.dismiss); pop.open()

    def _dispatch_sms_or_popup_otp(self, mobile_no, otp_code, purpose_label="Verification"):
        if kivy_platform == 'android':
            try:
                from android.permissions import check_permission, Permission
                if check_permission(Permission.SEND_SMS):
                    from jnius import autoclass
                    SmsManager = autoclass('android.telephony.SmsManager')
                    SmsManager.getDefault().sendTextMessage(
                        str(mobile_no), None,
                        f"Primary School Panauta ERP {purpose_label} OTP: {otp_code}", None, None
                    )
            except Exception:
                pass

        self._msg_popup(
            f'{purpose_label} OTP',
            f'Mobile: {mobile_no}\n\nYour 6-Digit OTP is:\n[  {otp_code}  ]\n\n(OTP has been auto-filled in the box below)'
        )

        # Windows डेस्कटॉप पर परीक्षण के लिए
        self._msg_popup(f'{purpose_label} OTP', f'Desktop Test Mode OTP for {mobile_no} is:\n\n{otp_code}')

    def _lookup_school_by_udise(self, udise_code):
        code = str(udise_code).strip()
        if code == '09191204201': return 'PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)'
        if os.path.exists(self.UDISE_CACHE_FILE):
            try:
                df_u = pd.read_excel(self.UDISE_CACHE_FILE, dtype=str)
                for _, r in df_u.iterrows():
                    if str(r.get('UDISE', '')).strip() == code:
                        s_nm = str(r.get('School Name', '')).strip()
                        if s_nm and s_nm.lower() != 'nan': return s_nm
            except Exception: pass
        try:
            import urllib.request, json
            url = f"https://udiseplus.gov.in{code}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode('utf-8', errors='ignore'))
                s_list = data.get('data') or data.get('schoolList') or []
                if s_list and isinstance(s_list, list):
                    sch_name = s_list.get('schoolName') or s_list.get('schName') or ''
                    dist_name = s_list.get('districtName') or ''
                    if sch_name: return (f"{sch_name} ({dist_name})".strip() if dist_name else sch_name).upper()
        except Exception: pass
        return ""
    def open_signup_popup(self, instance):
        is_mob = (kivy_platform != 'win')
        outer = BoxLayout(orientation='vertical', padding=dp(12) if is_mob else 15, spacing=dp(8))
        sc = ScrollView(do_scroll_x=False, do_scroll_y=True)
        form = GridLayout(cols=1, spacing=dp(8), size_hint_y=None, padding=(dp(4), dp(4)))
        form.bind(minimum_height=form.setter('height'))

        h_inp = dp(42) if is_mob else 36
        fs_lbl = sp(13) if is_mob else 13
        self.signup_photo_path = ""
        self._signup_otp_val = ""
        self._signup_otp_mob = ""

        photo_strip = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(74) if is_mob else 68, spacing=dp(10), padding=(dp(4), dp(2)))
        signup_img = Image(source=get_exe_safe_path('logo.png'), size_hint=(None, None), size=(dp(60), dp(68)) if is_mob else (56, 64), allow_stretch=True, keep_ratio=False)
        photo_strip.add_widget(signup_img)

        icon_btns = BoxLayout(orientation='vertical', spacing=dp(4))
        icon_btns.add_widget(Label(text='Profile Photo (<30KB)', color=(1, 1, 0.7, 1), bold=True, font_size=sp(12) if is_mob else 12, size_hint_y=None, height=dp(20), halign='left'))
        row_mini = BoxLayout(orientation='horizontal', spacing=dp(8), size_hint_y=None, height=dp(36))
        btn_s_cam = Button(text='CAMERA', size_hint_x=None, width=dp(85), background_color=(0.05, 0.45, 0.7, 1), bold=True, font_size=sp(11.5) if is_mob else 11)
        btn_s_gal = Button(text='GALLERY', size_hint_x=None, width=dp(85), background_color=(0.25, 0.25, 0.25, 1), bold=True, font_size=sp(11.5) if is_mob else 11)
        row_mini.add_widget(btn_s_cam); row_mini.add_widget(btn_s_gal)
        icon_btns.add_widget(row_mini); photo_strip.add_widget(icon_btns); form.add_widget(photo_strip)

        def _on_signup_photo(fp):
            if fp and os.path.exists(fp):
                import random
                dest_p = os.path.abspath(os.path.join(self.USER_PHOTO_DIR, f"signup_{random.randint(1000,9999)}.jpg"))
                comp_p = compress_image_under_30kb(fp, dest_p, max_kb=28)
                self.signup_photo_path = comp_p
                signup_img.source = comp_p; signup_img.reload()

        btn_s_cam.bind(on_press=lambda x: select_file_cross_platform("Select Photo", [("Images", "*.png *.jpg *.jpeg")], _on_signup_photo) if kivy_platform == 'win' else capture_mobile_camera_safe(os.path.abspath(os.path.join(self.USER_PHOTO_DIR, "signup_cam.jpg")), _on_signup_photo, self._msg_popup))
        btn_s_gal.bind(on_press=lambda x: select_file_cross_platform("Select Photo", [("Images", "*.png *.jpg *.jpeg")], _on_signup_photo))

        def add_field(label_txt, hint_txt, is_pass=False, max_c=None, digits_only=False):
            form.add_widget(Label(text=label_txt, color=(1, 1, 1, 1), bold=True, font_size=fs_lbl, size_hint_y=None, height=dp(22), halign='left'))
            ti = CustomText(hint_text=hint_txt, password=is_pass, max_chars=max_c, only_digits=digits_only, multiline=False, size_hint_y=None, height=h_inp)
            form.add_widget(ti)
            return ti

        in_name = add_field('Full Name *', 'Enter Your Full Name')

        form.add_widget(Label(text='Mobile Number (10 Digits) *', color=(1, 1, 1, 1), bold=True, font_size=fs_lbl, size_hint_y=None, height=dp(22), halign='left'))
        mob_verify_row = BoxLayout(orientation='horizontal', spacing=dp(6), size_hint_y=None, height=h_inp)
        in_mob = CustomText(hint_text='10-digit Mobile No.', max_chars=10, only_digits=True, multiline=False, size_hint_x=0.65)
        btn_s_otp = Button(text='SEND OTP', size_hint_x=0.35, background_color=(0.05, 0.5, 0.75, 1), bold=True, font_size=sp(12.5) if is_mob else 12)
        mob_verify_row.add_widget(in_mob); mob_verify_row.add_widget(btn_s_otp)
        form.add_widget(mob_verify_row)

        in_reg_otp = add_field('Mobile Verification OTP (6 Digits) *', 'Enter 6-Digit OTP', max_c=6, digits_only=True)

        def _send_signup_otp(x):
            mb = in_mob.text.strip()
            if len(mb) != 10 or not mb.isdigit():
                self._msg_popup('Alert', 'Please enter valid 10-digit Mobile Number first!'); return
            import random
            otp_c = str(random.randint(100000, 999999))
            self._signup_otp_val = otp_c
            self._signup_otp_mob = mb
            in_reg_otp.text = otp_c
            self._dispatch_sms_or_popup_otp(mb, otp_c, "Sign Up")

        btn_s_otp.bind(on_press=_send_signup_otp)

        in_email = add_field('Email ID *', 'example@gmail.com')

        form.add_widget(Label(text='School UDISE Code (11 Digits) *', color=(1, 1, 1, 1), bold=True, font_size=fs_lbl, size_hint_y=None, height=dp(22), halign='left'))
        udise_row = BoxLayout(orientation='horizontal', spacing=dp(6), size_hint_y=None, height=h_inp)
        in_udise = CustomText(hint_text='e.g. 09191204201', max_chars=11, only_digits=True, multiline=False, size_hint_x=0.68)
        btn_find_sch = Button(text='SEARCH', size_hint_x=0.32, background_color=(0.05, 0.5, 0.75, 1), bold=True, font_size=sp(12.5) if is_mob else 12)
        udise_row.add_widget(in_udise); udise_row.add_widget(btn_find_sch)
        form.add_widget(udise_row)

        in_school = add_field('School Name (Auto-Filled from UDISE) *', 'School Name will appear here')
        in_pass = add_field('Create Password *', 'Enter Password', is_pass=True)
        in_cpass = add_field('Confirm Password *', 'Re-enter Password', is_pass=True)

        in_udise.bind(text=lambda inst, val: setattr(in_school, 'text', self._lookup_school_by_udise(val.strip()) or in_school.text) if len(val.strip()) == 11 else None)
        btn_find_sch.bind(on_press=lambda x: setattr(in_school, 'text', self._lookup_school_by_udise(in_udise.text.strip()) or in_school.text) if len(in_udise.text.strip()) == 11 else self._msg_popup('UDISE Alert', 'Enter 11-digit UDISE Code!'))

        sc.add_widget(form); outer.add_widget(sc)

        b_bar = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44) if is_mob else 40)
        btn_reg = Button(text='VERIFY & REGISTER', background_color=(0.05, 0.55, 0.25, 1), bold=True, font_size=sp(14) if is_mob else 14)
        btn_cls = Button(text='CANCEL', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(14) if is_mob else 14)
        b_bar.add_widget(btn_reg); b_bar.add_widget(btn_cls); outer.add_widget(b_bar)

        pop_reg = Popup(title='Create Verified User Account (Sign Up)', content=outer, size_hint=(0.95, 0.92) if is_mob else (0.52, 0.90), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        btn_cls.bind(on_press=pop_reg.dismiss)
        def save_new_user(ins):
            nm, mb, otp_in, em, ud, sc_nm, pw, cpw = in_name.text.strip(), in_mob.text.strip(), in_reg_otp.text.strip(), in_email.text.strip(), in_udise.text.strip(), in_school.text.strip(), in_pass.text.strip(), in_cpass.text.strip()
            if not nm: self._msg_popup('Validation Error', 'Please enter Full Name!'); return
            if len(mb) != 10 or not mb.isdigit(): self._msg_popup('Validation Error', 'Please enter valid 10-digit Mobile Number!'); return
            if not self._signup_otp_val or mb != self._signup_otp_mob or otp_in != self._signup_otp_val:
                self._msg_popup('OTP Verification Required', 'Please click SEND OTP and verify your 6-digit Mobile OTP!'); return
            if '@' not in em or '.' not in em: self._msg_popup('Validation Error', 'Please enter a valid Email ID!'); return
            if len(ud) != 11 or not ud.isdigit(): self._msg_popup('Validation Error', 'UDISE Code must be 11 digits!'); return
            if not sc_nm: self._msg_popup('Validation Error', 'School Name cannot be blank!'); return
            if len(pw) < 4: self._msg_popup('Validation Error', 'Password must be at least 4 characters!'); return
            if pw != cpw: self._msg_popup('Validation Error', 'Password and Confirm Password do not match!'); return

            try:
                final_user_photo = ""
                if self.signup_photo_path and os.path.exists(self.signup_photo_path):
                    final_user_photo = os.path.abspath(os.path.join(self.USER_PHOTO_DIR, f"user_{mb}.jpg"))
                    if os.path.abspath(self.signup_photo_path) != final_user_photo:
                        shutil.copyfile(self.signup_photo_path, final_user_photo)

                df_new = pd.DataFrame([{'Name': nm.upper(), 'Mobile': mb, 'Email': em.lower(), 'UDISE': ud, 'School Name': sc_nm.upper(), 'Password': pw, 'Photo': final_user_photo}])
                if not os.path.exists(self.USERS_FILE):
                    df_new.to_excel(self.USERS_FILE, index=False)
                else:
                    df_old = pd.read_excel(self.USERS_FILE, dtype=str)
                    kept = [dict(r) for _, r in df_old.iterrows() if str(r.get('Mobile', '')).strip().replace('.0', '') != mb]
                    pd.concat([pd.DataFrame(kept, columns=df_old.columns), df_new], ignore_index=True).to_excel(self.USERS_FILE, index=False)

                df_u_new = pd.DataFrame([{'UDISE': ud, 'School Name': sc_nm.upper()}])
                if not os.path.exists(self.UDISE_CACHE_FILE):
                    df_u_new.to_excel(self.UDISE_CACHE_FILE, index=False)
                else:
                    df_u_old = pd.read_excel(self.UDISE_CACHE_FILE, dtype=str)
                    kept_u = [dict(r) for _, r in df_u_old.iterrows() if str(r.get('UDISE', '')).strip() != ud]
                    pd.concat([pd.DataFrame(kept_u, columns=df_u_old.columns), df_u_new], ignore_index=True).to_excel(self.UDISE_CACHE_FILE, index=False)

                self.username.text = mb
                self.password.text = pw
                if final_user_photo and os.path.exists(final_user_photo):
                    self.login_user_photo.source = final_user_photo
                    self.login_user_photo.reload()
                self.lbl_welcome_user.text = f"WELCOME, {nm.upper()}"

                # Sign Up के बाद लॉगिन को स्थायी रूप से Remember करें
                try:
                    import json
                    rem_data = {
                        'Name': nm.upper(),
                        'Mobile': mb,
                        'Password': pw,
                        'Email': em.lower(),
                        'UDISE': ud,
                        'School Name': sc_nm.upper(),
                        'Photo': final_user_photo
                    }
                    with open(os.path.join(DATA_DIR, 'Remembered_Login.json'), 'w', encoding='utf-8') as f_rem:
                        json.dump(rem_data, f_rem)
                except Exception:
                    pass

                pop_reg.dismiss()
                self._msg_popup('Account Verified & Created', f'Welcome {nm}!\nMobile {mb} verified & remembered.\nClick SIGN IN to open Dashboard.')
            except Exception as ex:
                self._msg_popup('Save Error', f'Could not save account: {str(ex)}')

        btn_reg.bind(on_press=save_new_user); pop_reg.open()

    def open_otp_login_popup(self, instance):
        is_mob = (kivy_platform != 'win')
        pl = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 18, spacing=dp(10))
        h_inp = dp(42) if is_mob else 36

        pl.add_widget(Label(text='Enter Registered Mobile Number:', color=(1, 1, 1, 1), bold=True, font_size=sp(13.5) if is_mob else 13, size_hint_y=None, height=dp(24)))
        mob_row = BoxLayout(spacing=dp(6), size_hint_y=None, height=h_inp)
        in_mob_otp = CustomText(text=self.username.text.strip(), hint_text='10-digit Mobile No.', max_chars=10, only_digits=True, multiline=False, size_hint_x=0.62)
        btn_send = Button(text='SEND OTP', size_hint_x=0.38, background_color=(0.05, 0.45, 0.75, 1), bold=True, font_size=sp(12.5) if is_mob else 12)
        mob_row.add_widget(in_mob_otp); mob_row.add_widget(btn_send); pl.add_widget(mob_row)

        pl.add_widget(Label(text='Enter 6-Digit OTP:', color=(1, 1, 1, 1), bold=True, font_size=sp(13.5) if is_mob else 13, size_hint_y=None, height=dp(24)))
        in_code = CustomText(hint_text='Enter 6-Digit OTP', max_chars=6, only_digits=True, multiline=False, size_hint_y=None, height=h_inp)
        pl.add_widget(in_code)

        btn_row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44) if is_mob else 40)
        btn_verify = Button(text='VERIFY & LOGIN', background_color=(0.05, 0.55, 0.25, 1), bold=True, font_size=sp(13) if is_mob else 13)
        btn_cls = Button(text='CANCEL', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(13) if is_mob else 13)
        btn_row.add_widget(btn_verify); btn_row.add_widget(btn_cls); pl.add_widget(btn_row)

        pop_otp = Popup(title='Login via Mobile OTP', content=pl, size_hint=(0.92, 0.48) if is_mob else (0.44, 0.42), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        btn_cls.bind(on_press=pop_otp.dismiss)
        self._login_otp_val = ""; self._login_otp_mob = ""; self._login_otp_user_row = None

        def _send_login_otp(x):
            mb = in_mob_otp.text.strip()
            if len(mb) != 10: self._msg_popup('Alert', 'Please enter 10-digit Mobile Number!'); return
            found_user = None
            if os.path.exists(self.USERS_FILE):
                try:
                    df_u = pd.read_excel(self.USERS_FILE, dtype=str)
                    for _, r in df_u.iterrows():
                        if str(r.get('Mobile', '')).strip().replace('.0', '') == mb:
                            found_user = dict(r); break
                except Exception: pass
            if not found_user:
                self._msg_popup('Not Registered', f'Mobile {mb} is not registered! Please Sign Up first.'); return
            import random
            otp_c = str(random.randint(100000, 999999))
            self._login_otp_val = otp_c; self._login_otp_mob = mb; self._login_otp_user_row = found_user
            in_code.text = otp_c
            self._dispatch_sms_or_popup_otp(mb, otp_c, "Login")

        def _verify_login_otp(x):
            if not self._login_otp_val or in_mob_otp.text.strip() != self._login_otp_mob:
                self._msg_popup('Alert', 'Please click SEND OTP first!'); return
            if in_code.text.strip() != self._login_otp_val:
                self._msg_popup('Invalid OTP', 'Entered OTP is incorrect!'); return
            u_pic = str(self._login_otp_user_row.get('Photo', '')).strip()
            if u_pic and u_pic.lower() != 'nan' and os.path.exists(u_pic):
                self.login_user_photo.source = u_pic; self.login_user_photo.reload()
            App.get_running_app().logged_in_user = self._login_otp_user_row
            self._save_remembered_session(self._login_otp_user_row)
            pop_otp.dismiss()
            if not self.manager.has_screen('dashboard'):
                self.manager.add_widget(DashboardScreen(name='dashboard'))
            self.manager.current = 'dashboard'

        btn_send.bind(on_press=_send_login_otp); btn_verify.bind(on_press=_verify_login_otp); pop_otp.open()

    def open_forgot_password_popup(self, instance):
        is_mob = (kivy_platform != 'win')
        pl = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 18, spacing=dp(10))
        h_inp = dp(42) if is_mob else 36

        pl.add_widget(Label(text='Enter Registered Mobile Number:', color=(1, 1, 1, 1), bold=True, font_size=sp(13.5) if is_mob else 13, size_hint_y=None, height=dp(24)))
        mob_row = BoxLayout(spacing=dp(6), size_hint_y=None, height=h_inp)
        in_reg_mob = CustomText(hint_text='10-digit Mobile No.', max_chars=10, only_digits=True, multiline=False, size_hint_x=0.62)
        btn_send_otp = Button(text='SEND OTP', size_hint_x=0.38, background_color=(0.05, 0.45, 0.75, 1), bold=True, font_size=sp(12.5) if is_mob else 12)
        mob_row.add_widget(in_reg_mob); mob_row.add_widget(btn_send_otp); pl.add_widget(mob_row)

        pl.add_widget(Label(text='Enter 6-Digit OTP:', color=(1, 1, 1, 1), bold=True, font_size=sp(13.5) if is_mob else 13, size_hint_y=None, height=dp(24)))
        in_otp = CustomText(hint_text='Enter OTP', max_chars=6, only_digits=True, multiline=False, size_hint_y=None, height=h_inp)
        pl.add_widget(in_otp)

        pl.add_widget(Label(text='New Password:', color=(1, 1, 1, 1), bold=True, font_size=sp(13.5) if is_mob else 13, size_hint_y=None, height=dp(24)))
        in_new_pw = CustomText(hint_text='Enter New Password', password=True, multiline=False, size_hint_y=None, height=h_inp)
        pl.add_widget(in_new_pw)

        pl.add_widget(Label(text='Confirm New Password:', color=(1, 1, 1, 1), bold=True, font_size=sp(13.5) if is_mob else 13, size_hint_y=None, height=dp(24)))
        in_cnew_pw = CustomText(hint_text='Confirm New Password', password=True, multiline=False, size_hint_y=None, height=h_inp)
        pl.add_widget(in_cnew_pw)

        btn_row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44) if is_mob else 40)
        btn_reset = Button(text='RESET PASSWORD', background_color=(0.05, 0.55, 0.25, 1), bold=True, font_size=sp(13) if is_mob else 13)
        btn_cancel = Button(text='CANCEL', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(13) if is_mob else 13)
        btn_row.add_widget(btn_reset); btn_row.add_widget(btn_cancel); pl.add_widget(btn_row)

        pop_fp = Popup(title='Forgot Password - OTP Recovery', content=pl, size_hint=(0.94, 0.72) if is_mob else (0.48, 0.65), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        btn_cancel.bind(on_press=pop_fp.dismiss)
        self._generated_otp = ""; self._otp_target_mobile = ""

        def send_otp_action(ins):
            mb = in_reg_mob.text.strip()
            if len(mb) != 10: self._msg_popup('Alert', 'Please enter 10-digit registered Mobile Number!'); return
            user_exists = False
            if os.path.exists(self.USERS_FILE):
                try:
                    df_u = pd.read_excel(self.USERS_FILE, dtype=str)
                    for _, r in df_u.iterrows():
                        if str(r.get('Mobile', '')).strip().replace('.0', '') == mb: user_exists = True; break
                except Exception: pass
            if not user_exists:
                self._msg_popup('Not Registered', f'Mobile Number {mb} is not registered!\nPlease Sign Up first.'); return
            import random
            otp_code = str(random.randint(100000, 999999))
            self._generated_otp = otp_code; self._otp_target_mobile = mb
            in_otp.text = otp_code
            self._dispatch_sms_or_popup_otp(mb, otp_code, "Password Reset")

        def reset_password_action(ins):
            mb, entered_otp, npw, cnpw = in_reg_mob.text.strip(), in_otp.text.strip(), in_new_pw.text.strip(), in_cnew_pw.text.strip()
            if not self._generated_otp or mb != self._otp_target_mobile:
                self._msg_popup('OTP Error', 'Please click SEND OTP first!'); return
            if entered_otp != self._generated_otp:
                self._msg_popup('Invalid OTP', 'Entered OTP is incorrect!'); return
            if len(npw) < 4: self._msg_popup('Validation Error', 'New Password must be at least 4 characters!'); return
            if npw != cnpw: self._msg_popup('Validation Error', 'Passwords do not match!'); return
            try:
                df_u = pd.read_excel(self.USERS_FILE, dtype=str)
                updated_rows = []
                for _, r in df_u.iterrows():
                    rd = dict(r)
                    if str(rd.get('Mobile', '')).strip().replace('.0', '') == mb: rd['Password'] = npw
                    updated_rows.append(rd)
                pd.DataFrame(updated_rows, columns=df_u.columns).to_excel(self.USERS_FILE, index=False)
                self._generated_otp = ""; self.username.text = mb; self.password.text = ""
                pop_fp.dismiss()
                self._msg_popup('Password Updated', 'Password reset successfully! Please login.')
            except Exception as ex:
                self._msg_popup('Error', f'Password update failed: {str(ex)}')

        btn_send_otp.bind(on_press=send_otp_action); btn_reset.bind(on_press=reset_password_action); pop_fp.open()

    def _save_remembered_session(self, user_dict, raw_pass=""):
        try:
            import json
            data_to_save = dict(user_dict)
            if raw_pass:
                data_to_save['Password'] = raw_pass
            with open(os.path.join(DATA_DIR, 'Remembered_Login.json'), 'w', encoding='utf-8') as f_rem:
                json.dump(data_to_save, f_rem)
        except Exception:
            pass

    def validate(self, instance):
        u_in, p_in = self.username.text.strip(), self.password.text.strip()
        if not u_in or not p_in:
            self._msg_popup('Login Alert', 'Please enter Mobile Number and Password!'); return

        if u_in == "admin" and p_in == "1234":
            admin_pic = os.path.abspath(os.path.join(self.USER_PHOTO_DIR, "user_admin.jpg"))
            if not os.path.exists(admin_pic) and self.login_direct_photo_path and os.path.exists(self.login_direct_photo_path):
                admin_pic = self.login_direct_photo_path
            App.get_running_app().logged_in_user = {
                'Name': 'Admin',
                'Photo': admin_pic if os.path.exists(admin_pic) else ''
            }
            if not self.manager.has_screen('dashboard'):
                self.manager.add_widget(DashboardScreen(name='dashboard'))
            self.manager.current = 'dashboard'
            return

        if os.path.exists(self.USERS_FILE):
            try:
                df_u = pd.read_excel(self.USERS_FILE, dtype=str)
                for _, r in df_u.iterrows():
                    if str(r.get('Mobile', '')).strip().replace('.0', '') == u_in and str(r.get('Password', '')).strip() == p_in:
                        u_pic = str(r.get('Photo', '')).strip()
                        if u_pic and u_pic.lower() != 'nan' and os.path.exists(u_pic):
                            self.login_user_photo.source = u_pic; self.login_user_photo.reload()
                        App.get_running_app().logged_in_user = dict(r)
                        if not self.manager.has_screen('dashboard'):
                            self.manager.add_widget(DashboardScreen(name='dashboard'))
                        self.manager.current = 'dashboard'; return
            except Exception: pass
        self._msg_popup('Login Failed', 'Invalid Mobile Number or Password! Use Sign Up or Login via OTP.')

class DashboardScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        is_mob = (kivy_platform != 'win')
        self.outer = BoxLayout(orientation='vertical')
        self.header = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(82) if is_mob else 100, padding=dp(5) if is_mob else 10, spacing=dp(5) if is_mob else 10)
        with self.header.canvas.before:
            Color(0.0, 0.35, 0.05, 1)
            self.hr = Rectangle(size=self.header.size, pos=self.header.pos)
        self.header.bind(size=lambda ins, val: setattr(self.hr, 'size', ins.size), pos=lambda ins, val: setattr(self.hr, 'pos', ins.pos))
        
        BASIC_LOGO_FILE = get_exe_safe_path('basic.png')
        if os.path.exists(BASIC_LOGO_FILE):
            self.header.add_widget(Image(source=BASIC_LOGO_FILE, size_hint_x=0.12 if is_mob else 0.09, allow_stretch=True))
        else:
            self.header.add_widget(BoxLayout(size_hint_x=0.09))
            
        tb = BoxLayout(orientation='vertical', size_hint_x=0.69 if is_mob else 0.72)
        self.lbl_dash_main = Label(text='PRIMARY SCHOOL PANAUTA - 09191204201', font_size=sp(12) if is_mob else 36, bold=True, color=(1, 0.9, 0, 1), halign='center', valign='middle')
        lbl_sub = Label(text='BLOCK- WAZIRGANJ, DISTRICT- BUDAUN, 243601', font_size=sp(10.5) if is_mob else 18, bold=True, color=(0.9, 1, 0.9, 1), halign='center', valign='middle')
        tb.add_widget(self.lbl_dash_main); tb.add_widget(lbl_sub)
        self.lbl_dash_main.bind(size=lambda ins, val: setattr(ins, 'text_size', ins.size))
        lbl_sub.bind(size=lambda ins, val: setattr(ins, 'text_size', ins.size))
        self.header.add_widget(tb)
        
        resolved_school_logo = get_exe_safe_path('logo.png')
        if os.path.exists(resolved_school_logo): 
            self.header.add_widget(Image(source=resolved_school_logo, size_hint_x=0.11 if is_mob else 0.08, allow_stretch=True))
        else:
            self.header.add_widget(BoxLayout(size_hint_x=0.08))

        # दाईं ओर यूज़र/एडमिन की फोटो आइकन और नाम
        user_badge = BoxLayout(orientation='vertical', size_hint_x=0.17 if is_mob else 0.11, spacing=2, padding=(2, 2))
        admin_default_pic = os.path.abspath(os.path.join('User_Photos', 'user_admin.jpg'))
        self.dash_user_img = Image(source=admin_default_pic if os.path.exists(admin_default_pic) else '', size_hint=(None, None), size=(dp(38), dp(38)) if is_mob else (50, 50), pos_hint={'center_x': 0.5}, allow_stretch=True, keep_ratio=False)
        self.dash_user_lbl = Label(text='Admin', font_size=sp(10) if is_mob else 12, bold=True, color=(1, 1, 1, 1), size_hint_y=None, height=dp(16) if is_mob else 20, halign='center')
        self.dash_user_lbl.bind(size=self.dash_user_lbl.setter('text_size'))
        user_badge.add_widget(self.dash_user_img)
        user_badge.add_widget(self.dash_user_lbl)
        self.header.add_widget(user_badge)

        # Windows फुल-स्क्रीन (Borderless) के लिए दाईं ओर Minimize (—) और Close (X) बटन
        if not is_mob:
            win_ctrl_box = BoxLayout(orientation='vertical', size_hint_x=None, width=38, spacing=6, padding=(2, 4))
            btn_win_close = Button(
                text='X',
                background_normal='',
                background_color=(0.82, 0.12, 0.12, 1),
                bold=True,
                font_size=14
            )
            btn_win_min = Button(
                text='—',
                background_normal='',
                background_color=(0.08, 0.42, 0.72, 1),
                bold=True,
                font_size=14
            )
            btn_win_close.bind(on_press=lambda x: App.get_running_app().stop())
            btn_win_min.bind(on_press=lambda x: Window.minimize())
            win_ctrl_box.add_widget(btn_win_close)
            win_ctrl_box.add_widget(btn_win_min)
            self.header.add_widget(win_ctrl_box)
            
        self.outer.add_widget(self.header)
        menu = ['HOME', 'STUDENT REGISTRATION', 'STUDENT ID CARD', 'STUDENT ATTENDANCE', 'MARKS ENTRY', 'RESULTS', 'HEIGHT & WEIGHT', 'D.B.T.', 'MDM', 'STAFF DETAIL', 'S.M.C. MEMBERS', 'COOK DETAILS', 'GRANT DETAILS', 'TRANSFER CERTIFICATE', 'PHOTO GALLERY', 'GOOGLE DRIVE SYNC', 'APP UPDATE', 'BACKUP DATA', 'RESTORE DATA', 'LOGOUT']

        if is_mob:
            # मोबाइल Portrait मोड: ऊपर क्षैतिज स्क्रॉल मेनू बार + नीचे 100% फुल पेज
            top_menu_scroll = ScrollView(size_hint=(1, None), height=dp(48), do_scroll_x=True, do_scroll_y=False)
            top_menu_box = BoxLayout(orientation='horizontal', spacing=dp(6), padding=(dp(6), dp(4)), size_hint_x=None)
            top_menu_box.bind(minimum_width=top_menu_box.setter('width'))
            for name in menu:
                btn_color = (0.7, 0.1, 0.1, 1) if name in ['EXIT', 'LOGOUT'] else ((0.05, 0.38, 0.72, 1) if name == 'HOME' else (0.02, 0.45, 0.2, 1))
                btn = Button(text=name, background_color=btn_color, font_size=sp(12), bold=True, size_hint=(None, 1), width=dp(165), background_normal='')
                btn.bind(on_press=self.menu_nav)
                top_menu_box.add_widget(btn)
            top_menu_scroll.add_widget(top_menu_box)
            self.outer.add_widget(top_menu_scroll)
            self.content_area = BoxLayout(orientation='vertical', size_hint=(1, 1), padding=dp(6))
            self.outer.add_widget(self.content_area)
        else:
            # Windows डेस्कटॉप मोड: पुराना साइडबार लेआउट 100% सुरक्षित
            self.main_layout = BoxLayout(orientation='horizontal')
            sidebar_container = BoxLayout(orientation='vertical', size_hint_x=0.20)
            with sidebar_container.canvas.before:
                Color(0.01, 0.28, 0.12, 1)
                self.sr = Rectangle(size=sidebar_container.size, pos=sidebar_container.pos)
            sidebar_container.bind(size=lambda ins, val: setattr(self.sr, 'size', ins.size), pos=lambda ins, val: setattr(self.sr, 'pos', ins.pos))
            sidebar_scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False, do_scroll_y=True)
            sidebar_buttons_grid = GridLayout(cols=1, spacing=8, padding=(10, 15, 10, 15), size_hint_y=None)
            sidebar_buttons_grid.bind(minimum_height=sidebar_buttons_grid.setter('height'))
            for name in menu:
                btn_color = (0.7, 0.1, 0.1, 1) if name in ['EXIT', 'LOGOUT'] else ((0.05, 0.38, 0.72, 1) if name == 'HOME' else (0.02, 0.45, 0.2, 1))
                btn = Button(text=name, background_color=btn_color, font_size=12, bold=True, size_hint_y=None, height=44, background_normal='')
                btn.bind(on_press=self.menu_nav)
                sidebar_buttons_grid.add_widget(btn)
            sidebar_scroll.add_widget(sidebar_buttons_grid)
            sidebar_container.add_widget(sidebar_scroll)
            self.content_area = BoxLayout(orientation='vertical', size_hint_x=0.80, padding=10)
            self.main_layout.add_widget(sidebar_container)
            self.main_layout.add_widget(self.content_area)
            self.outer.add_widget(self.main_layout)

        self.add_widget(self.outer)
        self.current_view = 'welcome'
        self.marks_tab_index = 0; self.reg_tab_index = 0; self.att_tab_index = 0
        self.show_welcome()
        Window.unbind(on_key_down=self.on_keyboard_down) if hasattr(Window, 'on_key_down') else None
        Window.bind(on_key_down=self.on_keyboard_down)
        Clock.schedule_once(lambda dt: self.trigger_silent_auto_pull_from_drive(), 3.0)
        Clock.schedule_interval(self.trigger_silent_auto_pull_from_drive, 30.0)

    def on_pre_enter(self, *args):
        u_info = getattr(App.get_running_app(), 'logged_in_user', None)
        if u_info and isinstance(u_info, dict):
            u_nm = str(u_info.get('Name', 'User')).strip()
            u_pic = str(u_info.get('Photo', '')).strip()
            sch_nm = str(u_info.get('School Name', '')).strip()
            ud_code = str(u_info.get('UDISE', '')).strip()
            if u_nm and u_nm.lower() != 'nan':
                self.dash_user_lbl.text = u_nm.split()[0]
            if u_pic and u_pic.lower() != 'nan' and os.path.exists(u_pic):
                self.dash_user_img.source = u_pic
                self.dash_user_img.reload()
            if sch_nm and sch_nm.lower() != 'nan' and hasattr(self, 'lbl_dash_main'):
                self.lbl_dash_main.text = f"{sch_nm} - {ud_code}" if ud_code else sch_nm

    def logout_user_action(self):
        App.get_running_app().logged_in_user = None
        rem_file = os.path.join(DATA_DIR, 'Remembered_Login.json')
        if os.path.exists(rem_file):
            try:
                os.remove(rem_file)
            except Exception:
                pass
        if not self.manager.has_screen('login'):
            self.manager.add_widget(LoginScreen(name='login'))
        self.manager.current = 'login'

    def popup(self, title, msg):
        # जब भी कोई डेटा Save/Update/Issue/Delete हो, तो पीछे से Download फ़ोल्डर में ऑटो-बैकअप करें
        if any(w in str(title).lower() for w in ['success', 'saved', 'issued', 'updated', 'purged', 'deleted']):
            try:
                if hasattr(self, 'sync_all_to_public_download_folder'):
                    self.sync_all_to_public_download_folder(silent=True)
            except Exception:
                pass

        is_mob = (kivy_platform != 'win')
        pl = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 20, spacing=dp(12) if is_mob else 10)
        lbl = Label(text=str(msg), halign='center', valign='middle', color=(1, 1, 1, 1), font_size=sp(14) if is_mob else 14)
        lbl.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(10), None)))
        pl.add_widget(lbl)
        cb = Button(text='OK', size_hint_y=None, height=dp(44) if is_mob else 40, background_color=(0.05, 0.55, 0.25, 1), bold=True, font_size=sp(15) if is_mob else 14)
        pl.add_widget(cb)
        pop = Popup(title=str(title), content=pl, size_hint=(0.90, 0.38) if is_mob else (0.5, 0.35), background='', background_color=(0.14, 0.14, 0.14, 0.98))

        def _close_dash_pop(ins=None):
            try:
                Window.unbind(on_key_down=_on_dash_pop_key)
            except Exception:
                pass
            pop.dismiss()

        def _on_dash_pop_key(window, key, scancode, codepoint, modifiers):
            if key in (13, 271, 27):  # Enter, Numpad Enter, ya Esc
                _close_dash_pop()
                return True
            return False

        cb.bind(on_press=_close_dash_pop)
        pop.bind(on_dismiss=lambda x: Window.unbind(on_key_down=_on_dash_pop_key))
        Window.bind(on_key_down=_on_dash_pop_key)
        pop.open()

    def show_welcome(self, force_reload=False):
        self.content_area.clear_widgets()
        self.current_view = 'welcome'
        if not force_reload and hasattr(self, '_cached_welcome_view') and self._cached_welcome_view is not None:
            if self._cached_welcome_view.parent:
                self._cached_welcome_view.parent.remove_widget(self._cached_welcome_view)
            self.content_area.add_widget(self._cached_welcome_view)
            return

        BULLETIN_DB = 'Bulletin_Database.xlsx'
        is_mob = (kivy_platform != 'win')
        
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.label import Label
        from kivy.uix.image import Image
        from kivy.uix.button import Button
        from kivy.uix.scrollview import ScrollView
        from kivy.graphics import Color, Rectangle
        from kivy.uix.popup import Popup
        from kivy.uix.behaviors import ButtonBehavior
        import os
        from datetime import datetime

        with self.content_area.canvas.before:
            Color(0.93, 0.94, 0.96, 1)
            self.welcome_canvas_rect = Rectangle(size=self.content_area.size, pos=self.content_area.pos)
        self.content_area.bind(size=lambda ins, val: setattr(self.welcome_canvas_rect, 'size', ins.size), pos=lambda ins, val: setattr(self.welcome_canvas_rect, 'pos', ins.pos))

        class ClickableImage(ButtonBehavior, Image):
            pass

        def open_image_zoom_popup(img_path, title_text):
            popup_layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
            large_img = Image(source=img_path, allow_stretch=True, keep_ratio=True, size_hint=(1, 0.88))
            popup_layout.add_widget(large_img)
            close_btn = Button(text="❌ CLOSE", size_hint=(1, 0.12), background_color=(0.7, 0.1, 0.1, 1), font_size=sp(15) if is_mob else 16, bold=True)
            popup_layout.add_widget(close_btn)
            image_popup = Popup(title=f"🔍 {title_text} - FULL VIEW", content=popup_layout, size_hint=(0.94, 0.82) if is_mob else (0.85, 0.85), auto_dismiss=True)
            close_btn.bind(on_release=image_popup.dismiss)
            image_popup.open()
        
        def _get_fast_home_thumb(orig_path):
            if not orig_path or not os.path.exists(orig_path):
                return orig_path
            thumb_dir = os.path.join(DATA_DIR, 'home_thumbs')
            os.makedirs(thumb_dir, exist_ok=True)
            thumb_p = os.path.join(thumb_dir, f"thumb_{os.path.basename(orig_path)}")
            if os.path.exists(thumb_p) and os.path.getmtime(thumb_p) >= os.path.getmtime(orig_path):
                return thumb_p
            return compress_image_under_30kb(orig_path, thumb_p, max_kb=25)

        def build_visual_card(img_name, cap_title, sub_text):
            card = BoxLayout(orientation='vertical', spacing=3, padding=5, size_hint_x=None if is_mob else 1, width=dp(165) if is_mob else 150)
            with card.canvas.before:
                Color(1, 1, 1, 1)
                card.rect = Rectangle(size=card.size, pos=card.pos)
            card.bind(size=lambda ins, val: setattr(ins.rect, 'size', ins.size), pos=lambda ins, val: setattr(card.rect, 'pos', ins.pos))
            
            resolved_photo_path = get_exe_safe_path(img_name)
            if os.path.exists(resolved_photo_path):
                fast_thumb_p = _get_fast_home_thumb(resolved_photo_path)
                img_widget = ClickableImage(source=fast_thumb_p, allow_stretch=True, keep_ratio=False, size_hint=(1, 0.68))
                img_widget.bind(on_release=lambda instance, hd_p=resolved_photo_path: open_image_zoom_popup(hd_p, cap_title))
                card.add_widget(img_widget)
            else:
                card.add_widget(Label(text="📸\n[Image Box]", color=(0.5, 0.5, 0.5, 1), font_size=sp(11) if is_mob else 11, halign='center', size_hint=(1, 0.68)))
                
            lbl_title = Label(text=f"📌 {cap_title}", color=(0.05, 0.2, 0.4, 1), font_size=sp(11.5) if is_mob else 12, bold=True, halign='center', valign='middle', size_hint=(1, 0.17))
            lbl_sub = Label(text=sub_text, color=(0.4, 0.4, 0.4, 1), font_size=sp(10) if is_mob else 10, halign='center', valign='middle', size_hint=(1, 0.15))
            lbl_title.bind(size=lambda ins, val: setattr(ins, 'text_size', ins.size))
            lbl_sub.bind(size=lambda ins, val: setattr(ins, 'text_size', ins.size))
            card.add_widget(lbl_title)
            card.add_widget(lbl_sub)
            return card

        def make_gallery_strip(items_list):
            row_box = BoxLayout(orientation='horizontal', spacing=dp(10) if is_mob else 12, size_hint_y=None, height=dp(155) if is_mob else 114)
            if is_mob:
                row_box.size_hint_x = None
                row_box.bind(minimum_width=row_box.setter('width'))
            for img, cap, sub in items_list:
                row_box.add_widget(build_visual_card(img, cap, sub))
            if is_mob:
                sc = ScrollView(size_hint=(1, None), height=dp(160), do_scroll_x=True, do_scroll_y=False)
                sc.add_widget(row_box)
                return sc
            return row_box

        if is_mob:
            outer_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True, scroll_wheel_distance=dp(65), smooth_scroll_end=10)
            split_master_box = BoxLayout(orientation='vertical', spacing=dp(12), padding=dp(8), size_hint_y=None)
            split_master_box.bind(minimum_height=split_master_box.setter('height'))
            left_panel = BoxLayout(orientation='vertical', spacing=dp(8), size_hint=(1, None))
            left_panel.bind(minimum_height=left_panel.setter('height'))
        else:
            split_master_box = BoxLayout(orientation='horizontal', spacing=15, padding=(10, 6, 10, 8))
            left_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True, size_hint_x=0.75, scroll_wheel_distance=55, smooth_scroll_end=10)
            left_panel = BoxLayout(orientation='vertical', spacing=8, size_hint=(1, None), padding=(2, 4, 8, 12))
            left_panel.bind(minimum_height=left_panel.setter('height'))

        # 📊 [LIVE INSPECTION SUMMARY TABLE - TOP CARD]
        insp_stats = self._compute_live_inspection_stats()
        summary_wrapper = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(210) if is_mob else 132,
            spacing=dp(6) if is_mob else 5,
            padding=dp(6) if is_mob else 5
        )
        with summary_wrapper.canvas.before:
            Color(0.04, 0.24, 0.42, 1)
            summary_wrapper.bg_r = Rectangle(size=summary_wrapper.size, pos=summary_wrapper.pos)
        summary_wrapper.bind(
            size=lambda ins, val: setattr(summary_wrapper.bg_r, 'size', ins.size),
            pos=lambda ins, val: setattr(summary_wrapper.bg_r, 'pos', ins.pos)
        )

        tbl_grid = GridLayout(cols=2 if is_mob else 4, spacing=(2, 2), size_hint_y=None, height=dp(140) if is_mob else 80)

        def _make_stat_tile(title_t, val_t, bg_c, val_c=(0.02, 0.16, 0.36, 1)):
            cell = BoxLayout(orientation='vertical', padding=(4, 2))
            with cell.canvas.before:
                Color(*bg_c)
                cell.r = Rectangle(size=cell.size, pos=cell.pos)
            cell.bind(size=lambda ins, val: setattr(cell.r, 'size', ins.size), pos=lambda ins, val: setattr(cell.r, 'pos', ins.pos))

            l1 = Label(text=f"[b]{title_t}[/b]", markup=True, font_size=sp(10.5) if is_mob else 10.5, bold=True, color=(0.12, 0.12, 0.12, 1), size_hint_y=0.42, halign='center', valign='middle')
            l2 = Label(text=f"[b]{val_t}[/b]", markup=True, font_size=sp(12.5) if is_mob else 12.5, bold=True, color=val_c, size_hint_y=0.58, halign='center', valign='middle')
            l1.bind(size=l1.setter('text_size'))
            l2.bind(size=l2.setter('text_size'))
            cell.add_widget(l1)
            cell.add_widget(l2)
            return cell

        tbl_grid.add_widget(_make_stat_tile(f"ACTIVE ENROLLMENT ({insp_stats['session']})", f"Total: {insp_stats['total']}  (B: {insp_stats['boys']} | G: {insp_stats['girls']})", (0.93, 0.97, 1.0, 1)))
        tbl_grid.add_widget(_make_stat_tile(f"TODAY ATTENDANCE ({insp_stats['today_date']})", f"Pres: {insp_stats['today_present']}/{insp_stats['total']} (B:{insp_stats['today_boys']} | G:{insp_stats['today_girls']})", (0.92, 0.99, 0.94, 1), (0.02, 0.45, 0.15, 1)))
        tbl_grid.add_widget(_make_stat_tile(f"TODAY MDM ({insp_stats['today_menu']})", f"Beneficiaries: {insp_stats['today_mdm']} Students", (1.0, 0.97, 0.90, 1), (0.65, 0.30, 0.0, 1)))
        tbl_grid.add_widget(_make_stat_tile("DBT PAYMENT STATUS", f"Received: {insp_stats['dbt_done']} / {insp_stats['total']}", (0.92, 0.99, 0.94, 1), (0.02, 0.45, 0.15, 1)))
        tbl_grid.add_widget(_make_stat_tile("AADHAAR PENDING", f"{insp_stats['no_adh']} Students", (1.0, 0.93, 0.93, 1), (0.75, 0.1, 0.1, 1)))
        tbl_grid.add_widget(_make_stat_tile("APAAR ID PENDING", f"{insp_stats['no_apr']} Students", (1.0, 0.93, 0.93, 1), (0.75, 0.1, 0.1, 1)))
        tbl_grid.add_widget(_make_stat_tile("SCHOOL UDISE & BLOCK", "09191204201 | Wazirganj", (0.93, 0.97, 1.0, 1)))
        tbl_grid.add_widget(_make_stat_tile(
            f"STAFF ({insp_stats.get('staff', 0)}) & SMC ({insp_stats.get('smc', 0)})",
            f"Pres: {insp_stats.get('staff_present', 0)} | Abs: {insp_stats.get('staff_absent', 0)} | Trg: {insp_stats.get('staff_training', 0)}",
            (0.95, 0.94, 0.99, 1),
            (0.25, 0.15, 0.55, 1)
        ))
        summary_wrapper.add_widget(tbl_grid)

        # नीचे तीनों त्वरित ऐक्शन बटन (मोबाइल पर 2 लाइनों में Wrap ताकि कभी ओवरलैप न हो)
        quick_act_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(44) if is_mob else 34, spacing=dp(6) if is_mob else 8)

        def _make_wrapped_summary_btn(txt_str, bg_clr):
            b = Button(
                text=txt_str,
                background_normal='',
                background_color=bg_clr,
                bold=True,
                font_size=sp(10.5) if is_mob else 11.5,
                halign='center',
                valign='middle',
                padding=(dp(4), dp(2))
            )
            b.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(6), ins.height - dp(4))))
            return b

        btn_today_att = _make_wrapped_summary_btn('SCAN TODAY\nATTENDANCE' if is_mob else 'SCAN TODAY ATTENDANCE', (0.08, 0.45, 0.78, 1))
        btn_insp_pdf = _make_wrapped_summary_btn('PRINT\nINSPECTION PDF' if is_mob else 'PRINT INSPECTION PDF', (0.85, 0.45, 0.0, 1))
        btn_wa_alert = _make_wrapped_summary_btn('WHATSAPP\nPARENT ALERT' if is_mob else 'WHATSAPP PARENT ALERT', (0.05, 0.60, 0.25, 1))
        btn_tch_att = _make_wrapped_summary_btn('SCAN TEACHER\nATTENDANCE' if is_mob else 'SCAN TEACHER ATT.', (0.35, 0.18, 0.58, 1))
        btn_m_log = _make_wrapped_summary_btn('MONTHLY\nATT. LOG' if is_mob else 'MONTHLY ATT. LOG', (0.05, 0.35, 0.58, 1))       
        
        btn_today_att.bind(on_press=lambda x: self.open_today_daily_attendance_scanner())
        btn_insp_pdf.bind(on_press=lambda x: self.generate_inspection_summary_pdf())
        btn_wa_alert.bind(on_press=lambda x: self.open_whatsapp_parent_alert_popup())
        btn_tch_att.bind(on_press=lambda x: self.open_teacher_daily_attendance_scanner())
        btn_m_log.bind(on_press=lambda x: self.open_monthly_daily_attendance_log_viewer())

        quick_act_row.add_widget(btn_today_att)
        quick_act_row.add_widget(btn_insp_pdf)
        quick_act_row.add_widget(btn_wa_alert)
        quick_act_row.add_widget(btn_tch_att)
        quick_act_row.add_widget(btn_m_log)
        summary_wrapper.add_widget(quick_act_row)

        lbl_wel = Label(
            text="Welcome to Primary School Panauta",
            font_size=sp(17) if is_mob else 19,
            bold=True,
            color=(0.05, 0.2, 0.4, 1),
            size_hint_y=None,
            height=dp(32) if is_mob else 28,
            halign='left',
            valign='middle'
        )
        lbl_wel.bind(size=lbl_wel.setter('text_size'))
        left_panel.add_widget(lbl_wel)
        left_panel.add_widget(summary_wrapper)

        school_activities = [
            ('smart_class.jpg', 'SMART CLASS', 'Use of ICT'),
            ('sports_day.jpg', 'Republic Day Program', 'Cultural Program'),
            ('mdm_dining.jpg', 'TLM Presentation', 'District Level TLM Exhibition')
        ]
        left_panel.add_widget(make_gallery_strip(school_activities))
        
        lbl_ach = Label(text="SCHOOL HISTORIC ACHIEVEMENTS & GLORY", font_size=sp(12.5) if is_mob else 11.5, bold=True, color=(0.5, 0.2, 0, 1), size_hint_y=None, height=dp(24) if is_mob else 18, halign='left', valign='middle')
        lbl_ach.bind(size=lbl_ach.setter('text_size'))
        left_panel.add_widget(lbl_ach)
        achievements_list = [
            ('achieve1.jpg', 'Dakshta Pariksha Award', 'Block Level Educational Excellence'),
            ('achieve2.jpg', 'Kabaddi CHAMPIONSHIP', 'Block Sports Tournament Winner'),
            ('achieve3.jpg', 'Report Card Distribution', '100% Standard Literacy Locked')
        ]
        left_panel.add_widget(make_gallery_strip(achievements_list))
        
        lbl_cmp = Label(text="SCHOOL CAMPUS INFRASTRUCTURE", font_size=sp(12.5) if is_mob else 11.5, bold=True, color=(0, 0.35, 0.2, 1), size_hint_y=None, height=dp(24) if is_mob else 18, halign='left', valign='middle')
        lbl_cmp.bind(size=lbl_cmp.setter('text_size'))
        left_panel.add_widget(lbl_cmp)
        campus_list = [
            ('campus1.jpg', 'MAIN SCHOOL BUILDING', 'Safe and Green Eco-Friendly Campus'),
            ('campus2.jpg', 'FLOWER HERBAL GARDEN', 'Clean Environment & Nature Study'),
            ('campus3.jpg', 'MORNING ASSEMBLY GROUND', 'Physical Fitness and Recreation Arena')
        ]
        left_panel.add_widget(make_gallery_strip(campus_list))
        if is_mob:
            split_master_box.add_widget(left_panel)
        else:
            left_scroll.add_widget(left_panel)
            split_master_box.add_widget(left_scroll)

        # ➡️ [LIVE BULLETIN BOARD PANEL - Marquee Ticker + Image/Document Viewer]
        right_bulletin_panel = BoxLayout(orientation='vertical', spacing=dp(8) if is_mob else 10, size_hint=(1, None) if is_mob else (0.25, 1), height=dp(360) if is_mob else 500, padding=dp(8) if is_mob else 6)
        with right_bulletin_panel.canvas.before:
            Color(0.12, 0.16, 0.22, 1)
            right_bulletin_panel.rect = Rectangle(size=right_bulletin_panel.size, pos=right_bulletin_panel.pos)
        right_bulletin_panel.bind(size=lambda ins, val: setattr(right_bulletin_panel.rect, 'size', ins.size), pos=lambda ins, val: setattr(right_bulletin_panel.rect, 'pos', ins.pos))
        
        right_bulletin_panel.add_widget(Label(text="LIVE BULLETIN BOARD", font_size=sp(15) if is_mob else 15, bold=True, color=(1, 1, 0.6, 1), size_hint_y=None, height=dp(28) if is_mob else 25))
        
        # 🎞️ चलता हुआ Live Marquee Ticker पट्टी
        marquee_bar = BoxLayout(size_hint_y=None, height=dp(28) if is_mob else 26, padding=(dp(6), 0))
        with marquee_bar.canvas.before:
            Color(0.65, 0.1, 0.1, 1)
            marquee_bar.rect = Rectangle(size=marquee_bar.size, pos=marquee_bar.pos)
        marquee_bar.bind(size=lambda ins, val: setattr(marquee_bar.rect, 'size', ins.size), pos=lambda ins, val: setattr(marquee_bar.rect, 'pos', ins.pos))
        
        marquee_lbl = Label(text="WELCOME TO DIGITAL NOTICE BOARD - PRIMARY SCHOOL PANAUTA   ***   ", font_size=sp(12) if is_mob else 12, bold=True, color=(1, 1, 0.85, 1), halign='left', valign='middle')
        marquee_bar.add_widget(marquee_lbl)
        right_bulletin_panel.add_widget(marquee_bar)

        btn_upload_bulletin = Button(text="UPLOAD NOTICE / PDF / DOC", background_color=(0.02, 0.45, 0.35, 1), bold=True, font_size=sp(13) if is_mob else 12, size_hint_y=None, height=dp(42) if is_mob else 36)
        
        def local_notice_upload_action(instance):
            def on_notice_picked(file_path):
                if not file_path:
                    return
                try:
                    import shutil
                    os.makedirs('Bulletin_Uploads', exist_ok=True)
                    f_base = os.path.basename(file_path)
                    dest_path = os.path.abspath(os.path.join('Bulletin_Uploads', f_base))
                    if os.path.abspath(file_path) != dest_path:
                        shutil.copyfile(file_path, dest_path)
                    
                    from kivy.uix.textinput import TextInput
                    from kivy.uix.popup import Popup
                    pl = BoxLayout(orientation='vertical', padding=dp(12) if is_mob else 10, spacing=dp(10) if is_mob else 8)
                    pl.add_widget(Label(text="Enter Brief Notice Headline Caption:", bold=True, color=(1,1,1,1), font_size=sp(14) if is_mob else 13))
                    cap_in = TextInput(multiline=False, size_hint_y=None, height=dp(44) if is_mob else 36, font_size=sp(15) if is_mob else 14)
                    pl.add_widget(cap_in)
                    btn_save_n = Button(text='PUBLISH TO BOARD', background_color=(0,0.6,0.1,1), bold=True, size_hint_y=None, height=dp(44) if is_mob else 38, font_size=sp(14) if is_mob else 13)
                    pl.add_widget(btn_save_n)
                    pop = Popup(title="Notice Caption Manager", content=pl, size_hint=(0.92, 0.42) if is_mob else (0.7, 0.35), background='', background_color=(0.14, 0.14, 0.14, 0.98))
                    
                    def commit_notice_to_excel(x):
                        txt_cap = cap_in.text.strip().upper() if cap_in.text.strip() else "OFFICIAL ORDER RELEASED"
                        new_row = {'Date': datetime.now().strftime("%d-%m-%Y"), 'Caption': txt_cap, 'File_Path': dest_path}
                        df_new = pd.DataFrame([new_row])
                        if not os.path.exists(BULLETIN_DB):
                            df_new.to_excel(BULLETIN_DB, index=False)
                        else:
                            pd.concat([pd.read_excel(BULLETIN_DB, dtype=str), df_new], ignore_index=True).to_excel(BULLETIN_DB, index=False)
                        pop.dismiss()
                        self.popup('Live', 'Notice published successfully!')
                        self.show_welcome(force_reload=True)
                        
                    btn_save_n.bind(on_press=commit_notice_to_excel)
                    pop.open()
                except Exception as ex:
                    self.popup('Error', str(ex))

            select_file_cross_platform(
                "Select Notice (Documents, PDF or Images)",
                [("Documents & Images", "*.pdf *.doc *.docx *.xlsx *.png *.jpg *.jpeg")],
                on_notice_picked
            )
        btn_upload_bulletin.bind(on_press=local_notice_upload_action)
        right_bulletin_panel.add_widget(btn_upload_bulletin)
        
        notices_scroll = ScrollView()
        notices_grid = GridLayout(cols=1, spacing=dp(10) if is_mob else 10, size_hint_y=None, padding=5)
        notices_grid.bind(minimum_height=notices_grid.setter('height'))
        
        ticker_headlines = []
        if os.path.exists(BULLETIN_DB):
            try:
                df_bulletin = pd.read_excel(BULLETIN_DB, dtype=str)
                all_notices = [dict(r_n) for _, r_n in df_bulletin.iterrows()]
                for row in reversed(all_notices):
                    n_date = str(row.get('Date', ''))
                    n_cap = str(row.get('Caption', ''))
                    n_path = str(row.get('File_Path', '')).strip()
                    ticker_headlines.append(f"[{n_date}] {n_cap}")
                    
                    low_p = n_path.lower()
                    if low_p.endswith('.pdf'):
                        badge_txt, badge_clr = "PDF", (0.80, 0.12, 0.12, 1)
                    elif low_p.endswith(('.png', '.jpg', '.jpeg', '.bmp')):
                        badge_txt, badge_clr = "IMG", (0.05, 0.55, 0.25, 1)
                    else:
                        badge_txt, badge_clr = "DOC", (0.08, 0.42, 0.78, 1)

                    notice_box = BoxLayout(orientation='horizontal', spacing=dp(8), padding=dp(6), size_hint_y=None, height=dp(76) if is_mob else 72)
                    with notice_box.canvas.before:
                        Color(0.2, 0.25, 0.35, 1)
                        notice_box.rect = Rectangle(size=notice_box.size, pos=notice_box.pos)
                    notice_box.bind(size=lambda ins, val: setattr(ins.rect, 'size', ins.size), pos=lambda ins, val: setattr(ins.rect, 'pos', ins.pos))
                    
                    # बाईं तरफ़ PDF / IMG / DOC आइकन बैज
                    btn_badge = Button(text=badge_txt, size_hint=(None, 1), width=dp(48) if is_mob else 46, background_normal='', background_color=badge_clr, bold=True, font_size=sp(12.5) if is_mob else 12)
                    
                    txt_col = BoxLayout(orientation='vertical', spacing=2)
                    txt_col.add_widget(Label(text=f"Date: {n_date}", font_size=sp(11) if is_mob else 11, color=(1, 1, 0.6, 1), bold=True, size_hint_y=None, height=dp(16) if is_mob else 16, halign='left'))
                    
                    btn_lnk = Button(text=n_cap, font_size=sp(13) if is_mob else 13, bold=True, color=(1,1,1,1), background_normal='', background_color=(0,0,0,0), halign='left', valign='middle')
                    btn_lnk.bind(size=btn_lnk.setter('text_size'))

                    def _open_notice_item(inst, pth=n_path, cap_t=n_cap):
                        real_p = pth if os.path.exists(pth) else os.path.join('Bulletin_Uploads', os.path.basename(pth))
                        if not os.path.exists(real_p):
                            self.popup('Alert', f'Notice file not found:\n{os.path.basename(pth)}'); return

                        # फ़ाइल के अंदर के असली हेडर (%PDF) से पहचानें कि यह PDF है या Image
                        is_real_pdf = real_p.lower().endswith('.pdf')
                        try:
                            with open(real_p, 'rb') as f_chk:
                                hdr_bytes = f_chk.read(5)
                                if hdr_bytes.startswith(b'%PDF'):
                                    is_real_pdf = True
                        except Exception:
                            pass

                        if is_real_pdf:
                            if not real_p.lower().endswith('.pdf'):
                                pdf_fixed = real_p + '.pdf'
                                shutil.copyfile(real_p, pdf_fixed)
                                real_p = pdf_fixed
                            open_file_cross_platform(real_p)
                        elif real_p.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp')):
                            box_z = BoxLayout(orientation='vertical', padding=10, spacing=10)
                            box_z.add_widget(Image(source=real_p, allow_stretch=True, keep_ratio=True, size_hint=(1, 0.88)))
                            bc = Button(text='CLOSE', size_hint=(1, 0.12), background_color=(0.75, 0.15, 0.15, 1), bold=True)
                            box_z.add_widget(bc)
                            pp = Popup(title=cap_t, content=box_z, size_hint=(0.94, 0.82) if is_mob else (0.8, 0.82))
                            bc.bind(on_press=pp.dismiss); pp.open()
                        else:
                            open_file_cross_platform(real_p)

                    btn_badge.bind(on_press=_open_notice_item)
                    btn_lnk.bind(on_press=_open_notice_item)
                    
                    txt_col.add_widget(btn_lnk)
                    notice_box.add_widget(btn_badge)
                    notice_box.add_widget(txt_col)
                    notices_grid.add_widget(notice_box)
            except Exception: 
                pass
        else:
            notice_box = BoxLayout(orientation='vertical', padding=6, size_hint_y=None, height=dp(65) if is_mob else 60)
            notice_box.add_widget(Label(text="NO OFFICIAL NOTICES YET\nWelcome to Digital Bulletin Center.", font_size=sp(12.5) if is_mob else 12, color=(0.8,0.8,0.8,1), halign='center'))
            notices_grid.add_widget(notice_box)
            
        notices_scroll.add_widget(notices_grid)
        right_bulletin_panel.add_widget(notices_scroll)

        # 🎞️ Marquee Ticker व Auto-Scroll एनिमेशन इंजन
        from kivy.clock import Clock
        if hasattr(self, '_bulletin_marquee_ev') and self._bulletin_marquee_ev:
            Clock.unschedule(self._bulletin_marquee_ev)

        full_ticker_str = ("   ***   ".join(ticker_headlines) + "   ***   ") if ticker_headlines else "WELCOME TO DIGITAL BULLETIN BOARD - PRIMARY SCHOOL PANAUTA   ***   "
        marquee_lbl.text = full_ticker_str

        def _tick_marquee(dt):
            if self.current_view != 'welcome':
                return
            t = marquee_lbl.text
            if len(t) > 1:
                marquee_lbl.text = t[1:] + t[0]

        self._bulletin_marquee_ev = Clock.schedule_interval(_tick_marquee, 0.35)

        split_master_box.add_widget(right_bulletin_panel)
        if is_mob:
            outer_scroll.add_widget(split_master_box)
            self._cached_welcome_view = outer_scroll
            self.content_area.add_widget(outer_scroll)
        else:
            self._cached_welcome_view = split_master_box
            self.content_area.add_widget(split_master_box)

# 🤖 [AUTO-DETECT GEMINI VISION CALLER]: उपलब्ध मॉडल खुद चुनकर इमेज स्कैन करने वाला इंजन
    def _call_gemini_vision_api(self, api_key, parts_list, timeout_sec=90):
        import json, ssl, urllib.request, urllib.error
        ctx = ssl._create_unverified_context()
        g_host = "generativelanguage" + ".googleapis.com"

        # 1. पहले Google API से इस Key पर उपलब्ध सक्रिय मॉडल्स की सूची निकालें
        active_models = []
        try:
            list_url = f"https://{g_host}/v1beta/models?key={api_key}"
            req_m = urllib.request.Request(list_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req_m, context=ctx, timeout=20) as r_m:
                m_data = json.loads(r_m.read().decode('utf-8'))
                for m_obj in m_data.get('models', []):
                    if 'generateContent' in m_obj.get('supportedGenerationMethods', []):
                        m_name = m_obj.get('name', '').replace('models/', '').strip()
                        if m_name:
                            active_models.append(m_name)
        except urllib.error.HTTPError as he:
            err_body = he.read().decode('utf-8', errors='ignore')
            raise Exception(f"API Key Error ({he.code}): {err_body[:220]}")

        # ऑडियो/TTS मॉडल्स को बाहर रखें और केवल असली Vision Flash मॉडल्स को प्राथमिकता दें
        excluded_tags = ('tts', 'audio', 'embedding', 'imagen', 'veo', 'aqa', 'robotics', 'computer-use')
        vision_models = [
            m for m in active_models
            if not any(tag in m.lower() for tag in excluded_tags)
        ]
        flash_models = [m for m in vision_models if 'flash' in m.lower()]
        candidates = flash_models + vision_models + ['gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-1.5-flash']
        # डुप्लीकेट हटाएं
        candidates = list(dict.fromkeys(candidates))

        payload_bytes = json.dumps({
            "contents": [{"parts": parts_list}],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 8192,
                "responseMimeType": "application/json"
            }
        }).encode('utf-8')

        last_err = "No valid Gemini model responded."
        for model_id in candidates:
            try:
                gen_url = f"https://{g_host}/v1beta/models/{model_id}:generateContent?key={api_key}"
                req = urllib.request.Request(
                    gen_url,
                    data=payload_bytes,
                    headers={'Content-Type': 'application/json'},
                    method='POST'
                )
                with urllib.request.urlopen(req, context=ctx, timeout=timeout_sec) as resp:
                    res_json = json.loads(resp.read().decode('utf-8'))
                raw_t = res_json['candidates'][0]['content']['parts'][0]['text'].strip()
                if raw_t.startswith('```'):
                    raw_t = raw_t.strip('`').replace('json', '', 1).strip()
                return raw_t
            except urllib.error.HTTPError as he:
                err_b = he.read().decode('utf-8', errors='ignore')
                last_err = f"HTTP {he.code} ({model_id}): {err_b[:200]}"
                if he.code in (400, 403):
                    raise Exception(last_err)
                continue
            except Exception as ex:
                last_err = str(ex)
                continue

        raise Exception(last_err)
    
    # 🧹 [AUTO-CLEAN TEMP SCAN IMAGES]: स्कैन होते ही अस्थायी रजिस्टर फ़ोटो को तुरंत डिलीट करना
    def _cleanup_temp_scan_images(self, page_paths_list):
        temp_prefixes = ('today_att_', 'tch_att_', 'scan_reg_', 'mdm_scan_', 'marks_scan_')
        for p_file in (page_paths_list or []):
            try:
                if p_file and os.path.exists(p_file):
                    base_nm = os.path.basename(p_file)
                    if base_nm.startswith(temp_prefixes) or os.path.dirname(os.path.abspath(p_file)) == os.path.abspath(DATA_DIR):
                        os.remove(p_file)
            except Exception:
                pass

    # 📷 ✍️ [TODAY'S STUDENT ATTENDANCE: AI REGISTER SCAN + MANUAL CLASS-WISE ENTRY]
    def open_today_daily_attendance_scanner(self):
        from datetime import datetime
        now = datetime.today()
        today_str = now.strftime('%d-%m-%Y')
        is_mob = (kivy_platform != 'win')

        saved_key = get_active_gemini_api_key() if 'get_active_gemini_api_key' in globals() else ''
        api_cfg_file = os.path.join(DATA_DIR, 'Gemini_API_Config.txt')
        if not saved_key and os.path.exists(api_cfg_file):
            try:
                with open(api_cfg_file, 'r', encoding='utf-8') as fk:
                    saved_key = fk.read().strip()
            except Exception:
                pass

        # पहले से सेव आज की क्लास-वाइज़ उपस्थिति लोड करें (यदि हो)
        existing_cls_counts = {f'Class {i}': {'b': 0, 'g': 0} for i in range(1, 6)}
        DAILY_ATT_DB = 'Daily_Attendance_Log.xlsx'
        if os.path.exists(DAILY_ATT_DB):
            try:
                df_ex = pd.read_excel(DAILY_ATT_DB, dtype=str)
                for _, rx in df_ex.iterrows():
                    if str(rx.get('Date', '')).strip() == today_str:
                        cn = str(rx.get('Class', '')).strip()
                        if cn in existing_cls_counts:
                            existing_cls_counts[cn]['b'] = int(float(rx.get('Boys Present', 0) or 0))
                            existing_cls_counts[cn]['g'] = int(float(rx.get('Girls Present', 0) or 0))
            except Exception:
                pass

        self._today_att_pages = []
        pl = BoxLayout(orientation='vertical', padding=dp(14) if is_mob else 16, spacing=dp(8))
        lbl_i = Label(
            text=f"Today's Student Attendance ({today_str}):\nScan Register Pages OR directly enter/edit Boys & Girls count below.",
            color=(1, 1, 1, 1),
            font_size=sp(12),
            size_hint_y=None,
            height=dp(44),
            halign='left'
        )
        lbl_i.bind(size=lbl_i.setter('text_size'))
        pl.add_widget(lbl_i)

        in_key = CustomText(text=saved_key, hint_text='Gemini API Key (For Register Scan)', password=True, multiline=False, size_hint_y=None, height=dp(38))
        pl.add_widget(in_key)

        row_add = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(42))
        btn_cam = Button(text='+ CAPTURE REGISTER', background_normal='', background_color=(0.08, 0.42, 0.78, 1), bold=True, font_size=sp(11.5))
        btn_gal = Button(text='+ GALLERY PAGES', background_normal='', background_color=(0.25, 0.35, 0.45, 1), bold=True, font_size=sp(11.5))
        btn_go = Button(text='SCAN & FILL', background_normal='', background_color=(0.45, 0.18, 0.68, 1), bold=True, font_size=sp(11.5))
        row_add.add_widget(btn_cam)
        row_add.add_widget(btn_gal)
        row_add.add_widget(btn_go)
        pl.add_widget(row_add)

        st_lbl = Label(text='Pages: 0  |  Live Total -> Boys: 0 | Girls: 0 | Total: 0', color=(1, 1, 0.6, 1), bold=True, font_size=sp(12.5), size_hint_y=None, height=dp(26))
        pl.add_widget(st_lbl)

        # क्लास-वाइज़ एडिटेबल टेबल (Class 1 से Class 5 तक Manual + Auto Scan दोनों के लिए)
        tbl_scroll = ScrollView(do_scroll_x=True, do_scroll_y=True, size_hint=(1, 1))
        cls_grid = GridLayout(cols=4, spacing=(4, 4), size_hint_x=None, size_hint_y=None, padding=4)
        cls_grid.bind(minimum_height=cls_grid.setter('height'))
        col_w_c = [dp(95), dp(105), dp(105), dp(105)] if is_mob else [130, 145, 145, 145]
        cls_grid.width = sum(col_w_c)
        cls_grid.cols_minimum = {i: col_w_c[i] for i in range(4)}

        hdrs_c = ['CLASS', 'BOYS PRESENT', 'GIRLS PRESENT', 'TOTAL (AUTO)']
        for idx_h, h_t in enumerate(hdrs_c):
            lh = Label(text=h_t, bold=True, color=(1, 1, 1, 1), font_size=sp(11.5) if is_mob else 12, size_hint=(None, None), width=col_w_c[idx_h], height=dp(36) if is_mob else 32)
            with lh.canvas.before:
                Color(0.05, 0.25, 0.45, 1)
                lh.r = Rectangle(size=lh.size, pos=lh.pos)
            lh.bind(size=lambda ins, val: setattr(ins.r, 'size', ins.size), pos=lambda ins, val: setattr(ins.r, 'pos', ins.pos))
            cls_grid.add_widget(lh)

        class_input_rows = {}

        def _recalc_all_classes(*args):
            tot_b, tot_g = 0, 0
            for c_name, w_dict in class_input_rows.items():
                try:
                    b_v = int(float(w_dict['boys'].text.strip() or 0))
                except Exception:
                    b_v = 0
                try:
                    g_v = int(float(w_dict['girls'].text.strip() or 0))
                except Exception:
                    g_v = 0
                row_t = b_v + g_v
                w_dict['total_lbl'].text = str(row_t)
                tot_b += b_v
                tot_g += g_v
            st_lbl.text = f"Pages: {len(self._today_att_pages)}  |  Live Total -> Boys: {tot_b} | Girls: {tot_g} | Total: {tot_b + tot_g}"

        row_h = dp(42) if is_mob else 36
        for i in range(1, 6):
            c_key = f'Class {i}'
            lc = Label(text=c_key, bold=True, color=(1, 1, 1, 1), font_size=sp(12.5) if is_mob else 13, size_hint=(None, None), width=col_w_c[0], height=row_h)
            with lc.canvas.before:
                Color(0.20, 0.22, 0.26, 1)
                lc.r = Rectangle(size=lc.size, pos=lc.pos)
            lc.bind(size=lambda ins, val: setattr(ins.r, 'size', ins.size), pos=lambda ins, val: setattr(ins.r, 'pos', ins.pos))

            in_b = CustomText(text=str(existing_cls_counts[c_key]['b']), input_filter='int', multiline=False, halign='center', size_hint=(None, None), width=col_w_c[1], height=row_h)
            in_g = CustomText(text=str(existing_cls_counts[c_key]['g']), input_filter='int', multiline=False, halign='center', size_hint=(None, None), width=col_w_c[2], height=row_h)

            lbl_t = Label(text='0', bold=True, color=(0.4, 1, 0.5, 1), font_size=sp(13) if is_mob else 13.5, size_hint=(None, None), width=col_w_c[3], height=row_h)
            with lbl_t.canvas.before:
                Color(0.16, 0.25, 0.18, 1)
                lbl_t.r = Rectangle(size=lbl_t.size, pos=lbl_t.pos)
            lbl_t.bind(size=lambda ins, val: setattr(ins.r, 'size', ins.size), pos=lambda ins, val: setattr(ins.r, 'pos', ins.pos))

            in_b.bind(text=_recalc_all_classes)
            in_g.bind(text=_recalc_all_classes)

            cls_grid.add_widget(lc)
            cls_grid.add_widget(in_b)
            cls_grid.add_widget(in_g)
            cls_grid.add_widget(lbl_t)
            class_input_rows[c_key] = {'boys': in_b, 'girls': in_g, 'total_lbl': lbl_t}

        tbl_scroll.add_widget(cls_grid)
        pl.add_widget(tbl_scroll)
        _recalc_all_classes()

        row_act = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
        btn_save_live = Button(text='SAVE & UPDATE LIVE', background_normal='', background_color=(0.05, 0.58, 0.25, 1), bold=True, font_size=sp(12))
        btn_cls = Button(text='CLOSE', size_hint_x=0.35, background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12))
        row_act.add_widget(btn_save_live)
        row_act.add_widget(btn_cls)
        pl.add_widget(row_act)

        pop = Popup(
            title="Today's Student Attendance (AI Scan + Manual Entry)",
            content=pl,
            size_hint=(0.95, 0.85) if is_mob else (0.62, 0.78),
            auto_dismiss=False,
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_cls.bind(on_press=lambda x: [self._cleanup_temp_scan_images(self._today_att_pages), pop.dismiss()])

        def _add_pgs(plist):
            if isinstance(plist, str):
                plist = [plist]
            for p in plist:
                if p and os.path.exists(p) and p not in self._today_att_pages:
                    self._today_att_pages.append(p)
            _recalc_all_classes()

        def _cam_capture_today(x):
            import random
            tmp_p = os.path.join(DATA_DIR, f'today_att_{len(self._today_att_pages)+1}_{random.randint(100,999)}.jpg')
            if kivy_platform == 'win':
                select_multiple_images_cross_platform("Select Today's Register Pages", _add_pgs)
            else:
                try:
                    from jnius import autoclass
                    from android import activity
                    PythonActivity = autoclass('org.kivy.android.PythonActivity')
                    Intent = autoclass('android.content.Intent')
                    MediaStore = autoclass('android.provider.MediaStore')
                    FileOutputStream = autoclass('java.io.FileOutputStream')
                    CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')

                    def _on_res(req_c, res_c, intent):
                        if req_c == 9012:
                            try:
                                activity.unbind(on_activity_result=_on_res)
                            except Exception:
                                pass
                            if res_c == -1 and intent is not None:
                                try:
                                    ext_b = intent.getExtras()
                                    if ext_b is not None and ext_b.get("data") is not None:
                                        fos = FileOutputStream(tmp_p)
                                        ext_b.get("data").compress(CompressFormat.JPEG, 92, fos)
                                        fos.close()
                                        Clock.schedule_once(lambda dt: open_register_split_crop_popup(tmp_p, tmp_p + "_crop.jpg", "student", _add_pgs), 0.1)
                                        return
                                    d_uri = intent.getData()
                                    if d_uri is not None:
                                        res_obj = PythonActivity.mActivity.getContentResolver()
                                        inp = res_obj.openInputStream(d_uri)
                                        with open(tmp_p, "wb") as fo:
                                            buf = bytearray(8192)
                                            while True:
                                                n = inp.read(buf)
                                                if n <= 0:
                                                    break
                                                fo.write(bytes(buf[:n]))
                                        inp.close()
                                        Clock.schedule_once(lambda dt: open_register_split_crop_popup(tmp_p, tmp_p + "_crop.jpg", "student", _add_pgs), 0.1)
                                except Exception:
                                    pass

                    activity.bind(on_activity_result=_on_res)
                    PythonActivity.mActivity.startActivityForResult(Intent(MediaStore.ACTION_IMAGE_CAPTURE), 9012)
                except Exception as err:
                    self.popup('Camera Error', str(err))

        btn_cam.bind(on_press=_cam_capture_today)
        btn_gal.bind(on_press=lambda x: select_multiple_images_cross_platform("Select Today's Register Pages", _add_pgs))

        def _process_today_registers(x):
            api_key = in_key.text.strip()
            if not api_key or not self._today_att_pages:
                self.popup('Alert', 'Please add register photo(s) first, OR enter numbers directly in table below!')
                return
            try:
                with open(api_cfg_file, 'w', encoding='utf-8') as fk:
                    fk.write(api_key)
            except Exception:
                pass

            st_lbl.text = 'Scanning register pages & filling Class 1-5 boxes...'
            btn_go.disabled = True
            pages_cp = list(self._today_att_pages)
            day_num = now.day

            db_students_map = {}
            db_name_map = {}
            if os.path.exists(EXCEL_FILE):
                try:
                    all_st = self._get_fast_excel_records(EXCEL_FILE)
                    tc_srs = self._get_tc_issued_sr_set() if hasattr(self, '_get_tc_issued_sr_set') else set()
                    for r in all_st:
                        raw_sr = str(r.get('SR NO', '')).strip().split('.')[0].strip()
                        sr_digits = ''.join(filter(str.isdigit, raw_sr))
                        if sr_digits and sr_digits in tc_srs:
                            continue
                        cls_db = str(r.get('CLASS', '')).strip()
                        gen_db = str(r.get('GENDER', r.get('SEX', ''))).strip().lower()
                        st_n_clean = ''.join(c for c in str(r.get('NAME', '')).upper() if c.isalpha())
                        info_obj = {'class': cls_db, 'gender': gen_db, 'sr': sr_digits}
                        if sr_digits:
                            db_students_map[sr_digits] = info_obj
                        if st_n_clean and cls_db:
                            db_name_map[(cls_db, st_n_clean)] = info_obj
                            if st_n_clean not in db_name_map:
                                db_name_map[st_n_clean] = info_obj
                except Exception:
                    pass

            def _bg_count():
                try:
                    import base64, json, io
                    from PIL import Image as PILImage

                    all_extracted_rows = []
                    valid_pages = [p for p in pages_cp if p and os.path.exists(p)]

                    for pg_idx, p_im in enumerate(valid_pages, start=1):
                        Clock.schedule_once(lambda dt, idx=pg_idx, tot=len(valid_pages): setattr(st_lbl, 'text', f'Scanning Full Page {idx} of {tot} (Class Header + SR/Name)...'), 0)

                        with PILImage.open(p_im) as im_orig:
                            im_rgb = im_orig.convert('RGB')
                            w_img, h_img = im_rgb.size
                            if w_img > 1800:
                                new_h = int((1800.0 / w_img) * h_img)
                                im_rgb = im_rgb.resize((1800, new_h), getattr(PILImage, 'Resampling', PILImage).LANCZOS)
                            buf_io = io.BytesIO()
                            im_rgb.save(buf_io, format='JPEG', quality=90)
                            b64_img = base64.b64encode(buf_io.getvalue()).decode('utf-8')

                        prompt_t = (
                            f"You are reading ONE full open Indian primary school attendance register spread (Page {pg_idx}). "
                            f"1. Look at the top of the left page to read the exact Class header (e.g., 'CLASS-1', 'CLASS-2', 'CLASS-3', 'CLASS-4', or 'CLASS-5'). "
                            f"2. Look at the right page date columns (13 to 31). Locate date column '{day_num}'. If column '{day_num}' is blank (e.g. Sunday), use the RIGHTMOST filled date column that has handwritten P/A marks (such as '26'). "
                            f"3. Read EVERY student row from top to bottom. For each row extract: "
                            f"   - 's': Admission No (Col 2, leave '' if blank). "
                            f"   - 'n': Student Name (Col 3). "
                            f"   - 'c': Exact Class ('Class 1', 'Class 2', 'Class 3', 'Class 4', or 'Class 5'). "
                            f"   - 'g': Ink color of Student Name in Col 3 ('G' if RED ink, 'B' if BLUE ink). "
                            f"   - 'm': Mark in the target date column ('P' if blue ink P, 'A' if red ink A). "
                            f"Return ONLY JSON: {{\"rows\": [{{\"s\": \"1347\", \"n\": \"Bharti\", \"c\": \"Class 4\", \"g\": \"G\", \"m\": \"P\"}}]}}"
                        )

                        parts = [
                            {"text": prompt_t},
                            {"inline_data": {"mime_type": "image/jpeg", "data": b64_img}}
                        ]
                        raw_t = self._call_gemini_vision_api(api_key, parts, timeout_sec=90)
                        try:
                            res_obj = json.loads(raw_t)
                        except Exception:
                            last_b = raw_t.rfind('}')
                            res_obj = json.loads(raw_t[:last_b+1] + ']}') if last_b != -1 else {'rows': []}

                        pg_rows = res_obj.get('rows', []) if isinstance(res_obj, dict) else res_obj
                        if isinstance(pg_rows, list):
                            all_extracted_rows.extend(pg_rows)

                    def _fill_table_ui(dt):
                        tally = {f'Class {i}': {'b': 0, 'g': 0} for i in range(1, 6)}
                        seen_keys = set()

                        for idx_r, item in enumerate(all_extracted_rows):
                            st_mark = str(item.get('m', item.get('status', ''))).strip().upper()
                            if st_mark not in ['P', 'PRESENT', '1', '✓']:
                                continue

                            raw_s = str(item.get('s', item.get('sr_no', ''))).strip().split('.')[0].strip()
                            sr_val = ''.join(filter(str.isdigit, raw_s))
                            st_nm_raw = str(item.get('n', '')).strip().upper()
                            st_nm_alpha = ''.join(c for c in st_nm_raw if c.isalpha())

                            # पेज की क्लास को मानकीकृत ('Class 1'..'Class 5') करें
                            raw_c_digits = ''.join(filter(str.isdigit, str(item.get('c', ''))))
                            page_cls = f"Class {raw_c_digits[0]}" if raw_c_digits and raw_c_digits[0] in '12345' else ''

                            # 1. पहले SR No से, फिर (Class + Name) से, और फिर Name से Student Database में खोजें
                            db_info = db_students_map.get(sr_val) if sr_val else None
                            if not db_info and page_cls and st_nm_alpha:
                                db_info = db_name_map.get((page_cls, st_nm_alpha))
                            if not db_info and st_nm_alpha:
                                db_info = db_name_map.get(st_nm_alpha)

                            if db_info:
                                c_nm = db_info.get('class', page_cls)
                                g_db = db_info.get('gender', '')
                                is_girl = any(k in g_db for k in ['girl', 'female', 'f'])
                                dedup_k = f"SR_{db_info['sr']}" if db_info.get('sr') else f"NM_{c_nm}_{st_nm_alpha}"
                            else:
                                c_nm = page_cls if page_cls in tally else 'Class 1'
                                g_ink = str(item.get('g', '')).strip().upper()
                                is_girl = g_ink.startswith('G')
                                dedup_k = f"RAW_{c_nm}_{st_nm_alpha}_{idx_r}"

                            if dedup_k in seen_keys:
                                continue
                            seen_keys.add(dedup_k)

                            if c_nm not in tally:
                                continue

                            if is_girl:
                                tally[c_nm]['g'] += 1
                            else:
                                tally[c_nm]['b'] += 1

                        for ck, w_d in class_input_rows.items():
                            w_d['boys'].text = str(tally[ck]['b'])
                            w_d['girls'].text = str(tally[ck]['g'])
                        _recalc_all_classes()
                        btn_go.disabled = False

                    Clock.schedule_once(_fill_table_ui, 0)
                except Exception as ex:
                    err_s = str(ex)
                    Clock.schedule_once(lambda dt: [setattr(btn_go, 'disabled', False), self.popup('Scan Error', err_s)], 0)
            
            import threading
            threading.Thread(target=_bg_count, daemon=True).start()

        btn_go.bind(on_press=_process_today_registers)

        def _save_verified_student_att(x):
            new_rows = []
            tot_b, tot_g = 0, 0
            for c_k, w_d in class_input_rows.items():
                try:
                    b_v = int(float(w_d['boys'].text.strip() or 0))
                except Exception:
                    b_v = 0
                try:
                    g_v = int(float(w_d['girls'].text.strip() or 0))
                except Exception:
                    g_v = 0
                tot_b += b_v
                tot_g += g_v
                if (b_v + g_v) > 0:
                    new_rows.append({
                        'Date': today_str, 'Class': c_k,
                        'Boys Present': b_v, 'Girls Present': g_v,
                        'Total Present': b_v + g_v
                    })

            if os.path.exists(DAILY_ATT_DB):
                df_o = pd.read_excel(DAILY_ATT_DB, dtype=str)
                kept = [dict(ro) for _, ro in df_o.iterrows() if str(ro.get('Date', '')).strip() != today_str]
                df_kept = pd.DataFrame(kept, columns=df_o.columns)
                if new_rows:
                    pd.concat([df_kept, pd.DataFrame(new_rows)], ignore_index=True).to_excel(DAILY_ATT_DB, index=False)
                else:
                    df_kept.to_excel(DAILY_ATT_DB, index=False)
            elif new_rows:
                pd.DataFrame(new_rows).to_excel(DAILY_ATT_DB, index=False)

            self._cleanup_temp_scan_images(self._today_att_pages)
            pop.dismiss()
            self.show_welcome(force_reload=True)
            self.popup('Today Attendance Saved!', f"Date: {today_str}\nBoys Present: {tot_b}\nGirls Present: {tot_g}\nTotal Present: {tot_b + tot_g}\nLive Summary & Monthly Log Updated!")

        btn_save_live.bind(on_press=_save_verified_student_att)
        pop.open()

    # 👨‍🏫 📷 [TEACHER DAILY ATTENDANCE SCANNER: ZOOM CROP + PRESENT / ABSENT / ON TRAINING]
    def open_teacher_daily_attendance_scanner(self):
        from datetime import datetime
        now = datetime.today()
        today_str = now.strftime('%d-%m-%Y')
        is_mob = (kivy_platform != 'win')

        saved_key = get_active_gemini_api_key() if 'get_active_gemini_api_key' in globals() else ''
        api_cfg_file = os.path.join(DATA_DIR, 'Gemini_API_Config.txt')
        if not saved_key and os.path.exists(api_cfg_file):
            try:
                with open(api_cfg_file, 'r', encoding='utf-8') as fk:
                    saved_key = fk.read().strip()
            except Exception:
                pass

        staff_master = []
        if os.path.exists('Staff_Database.xlsx'):
            try:
                df_stf = pd.read_excel('Staff_Database.xlsx', dtype=str)
                for _, rs in df_stf.iterrows():
                    t_nm = str(rs.get("TEACHER'S NAME", '')).strip()
                    if not t_nm or t_nm.lower() in ['nan', 'none']:
                        continue
                    g_raw = str(rs.get('GENDER', rs.get('SEX', rs.get('GENDER / SEX', '')))).strip()
                    if not g_raw or g_raw.lower() in ['nan', 'none']:
                        g_raw = 'Female' if any(fn in t_nm.lower() for fn in ['archana', 'kumari', 'devi']) else 'Male'

                    staff_master.append({
                        'ehrms': str(rs.get('EHRMS ID', '')).split('.')[0].strip(),
                        'name': t_nm.upper(),
                        'designation': str(rs.get('DESIGNATION', 'Assistant Teacher')).strip(),
                        'gender': g_raw.capitalize()
                    })
            except Exception:
                pass

        self._tch_att_pages = []
        pl = BoxLayout(orientation='vertical', padding=dp(14) if is_mob else 16, spacing=dp(8))
        lbl_i = Label(
            text=f"Teacher Attendance Scanner ({today_str}):\n1. Capture or select Teacher Register page.\n2. Verify Status (Present / Absent / On Training), Leave Type & Ref. No. / Note.",
            color=(1, 1, 1, 1),
            font_size=sp(12),
            size_hint_y=None,
            height=dp(54),
            halign='left'
        )
        lbl_i.bind(size=lbl_i.setter('text_size'))
        pl.add_widget(lbl_i)

        in_key = CustomText(text=saved_key, hint_text='Gemini API Key', password=True, multiline=False, size_hint_y=None, height=dp(40))
        pl.add_widget(in_key)

        row_add = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(42))
        btn_cam = Button(text='+ CAPTURE REGISTER', background_normal='', background_color=(0.08, 0.42, 0.78, 1), bold=True, font_size=sp(11.5))
        btn_gal = Button(text='+ GALLERY PHOTO', background_normal='', background_color=(0.25, 0.35, 0.45, 1), bold=True, font_size=sp(11.5))
        btn_scan = Button(text='SCAN & PREVIEW', background_normal='', background_color=(0.45, 0.18, 0.68, 1), bold=True, font_size=sp(11.5))
        row_add.add_widget(btn_cam)
        row_add.add_widget(btn_gal)
        row_add.add_widget(btn_scan)
        pl.add_widget(row_add)

        st_lbl = Label(text=f'Loaded {len(staff_master)} Teachers  |  Photos: 0', color=(1, 1, 0.6, 1), bold=True, font_size=sp(12), size_hint_y=None, height=dp(24))
        pl.add_widget(st_lbl)

        prev_scroll = ScrollView(do_scroll_x=True, do_scroll_y=True, size_hint=(1, 1))
        prev_grid = GridLayout(cols=7, spacing=(2, 2), size_hint_x=None, size_hint_y=None, padding=2)
        prev_grid.bind(minimum_height=prev_grid.setter('height'))
        col_w_t = [dp(80), dp(145), dp(115), dp(70), dp(115), dp(90), dp(145)] if is_mob else [75, 140, 110, 65, 110, 85, 145]
        prev_grid.width = sum(col_w_t)
        prev_grid.cols_minimum = {i: col_w_t[i] for i in range(7)}
        prev_scroll.add_widget(prev_grid)
        pl.add_widget(prev_scroll)

        row_act = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44))
        btn_save_live = Button(text='SAVE & UPDATE LIVE', background_normal='', background_color=(0.05, 0.58, 0.25, 1), bold=True, font_size=sp(12.5))
        btn_cls = Button(text='CLOSE', size_hint_x=0.35, background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12.5))
        row_act.add_widget(btn_save_live)
        row_act.add_widget(btn_cls)
        pl.add_widget(row_act)

        pop = Popup(
            title='Teacher Daily Attendance Scanner & Verification',
            content=pl,
            size_hint=(0.96, 0.88) if is_mob else (0.78, 0.84),
            auto_dismiss=False,
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_cls.bind(on_press=lambda x: [self._cleanup_temp_scan_images(self._tch_att_pages), pop.dismiss()])

        editable_rows_widgets = []

        def _render_editable_preview(records_list):
            prev_grid.clear_widgets()
            editable_rows_widgets.clear()
            hdrs = ['EHRMS ID', 'Teacher Name', 'Designation', 'Gender', 'Status', 'Leave Type', 'Ref. No. / Training Note']
            for idx_h, h_txt in enumerate(hdrs):
                lh = Label(text=h_txt, bold=True, color=(1, 1, 1, 1), font_size=sp(11) if is_mob else 11, size_hint=(None, None), width=col_w_t[idx_h], height=dp(34) if is_mob else 30)
                with lh.canvas.before:
                    Color(0.05, 0.25, 0.45, 1)
                    lh.r = Rectangle(size=lh.size, pos=lh.pos)
                lh.bind(size=lambda ins, val: setattr(ins.r, 'size', ins.size), pos=lambda ins, val: setattr(ins.r, 'pos', ins.pos))
                prev_grid.add_widget(lh)

            for rec in records_list:
                row_h = dp(38) if is_mob else 34
                for idx_c, key_n in enumerate(['ehrms', 'name', 'designation', 'gender']):
                    lc = Label(text=str(rec.get(key_n, '')), color=(1, 1, 1, 1), font_size=sp(11) if is_mob else 11, size_hint=(None, None), width=col_w_t[idx_c], height=row_h)
                    prev_grid.add_widget(lc)

                raw_st = str(rec.get('status', 'Present')).strip().lower()
                if 'train' in raw_st or 'duty' in raw_st:
                    st_val = 'On Training'
                elif 'abs' in raw_st:
                    st_val = 'Absent'
                else:
                    st_val = 'Present'

                sp_st = CustomSpinner(text=st_val, values=('Present', 'Absent', 'On Training'), size_hint=(None, None), width=col_w_t[4], height=row_h)

                lv_raw = str(rec.get('leave_type', 'None')).strip().upper()
                lv_val = lv_raw if lv_raw in ['CL', 'ML', 'CCL', 'EL', 'Training'] else 'None'
                sp_lv = CustomSpinner(text=lv_val, values=('None', 'CL', 'ML', 'CCL', 'EL', 'Training'), size_hint=(None, None), width=col_w_t[5], height=row_h)

                in_ref = CustomText(text=str(rec.get('ref_no', '')).strip(), hint_text='Ref / Note', multiline=False, size_hint=(None, None), width=col_w_t[6], height=row_h)

                prev_grid.add_widget(sp_st)
                prev_grid.add_widget(sp_lv)
                prev_grid.add_widget(in_ref)
                editable_rows_widgets.append((rec, sp_st, sp_lv, in_ref))

        init_list = [{'ehrms': s['ehrms'], 'name': s['name'], 'designation': s['designation'], 'gender': s['gender'], 'status': 'Present', 'leave_type': 'None', 'ref_no': ''} for s in staff_master]
        _render_editable_preview(init_list)

        def _add_tch_pgs(plist):
            if isinstance(plist, str):
                plist = [plist]
            for p in plist:
                if p and os.path.exists(p) and p not in self._tch_att_pages:
                    self._tch_att_pages.append(p)
            st_lbl.text = f'Loaded {len(staff_master)} Teachers  |  Photos: {len(self._tch_att_pages)}'

        def _cam_tch(x):
            import random
            tmp_p = os.path.join(DATA_DIR, f'tch_att_{len(self._tch_att_pages)+1}_{random.randint(100,999)}.jpg')
            if kivy_platform == 'win':
                select_multiple_images_cross_platform("Select Teacher Attendance Register", _add_tch_pgs)
            else:
                try:
                    from jnius import autoclass
                    from android import activity
                    PythonActivity = autoclass('org.kivy.android.PythonActivity')
                    Intent = autoclass('android.content.Intent')
                    MediaStore = autoclass('android.provider.MediaStore')
                    FileOutputStream = autoclass('java.io.FileOutputStream')
                    CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')

                    def _on_t_res(req_c, res_c, intent):
                        if req_c == 9015:
                            try:
                                activity.unbind(on_activity_result=_on_t_res)
                            except Exception:
                                pass
                            if res_c == -1 and intent is not None:
                                try:
                                    ext_b = intent.getExtras()
                                    if ext_b is not None and ext_b.get("data") is not None:
                                        fos = FileOutputStream(tmp_p)
                                        ext_b.get("data").compress(CompressFormat.JPEG, 92, fos)
                                        fos.close()
                                        Clock.schedule_once(lambda dt: open_register_split_crop_popup(tmp_p, tmp_p + "_crop.jpg", "teacher", _add_tch_pgs), 0.1)
                                        return
                                    d_uri = intent.getData()
                                    if d_uri is not None:
                                        res_obj = PythonActivity.mActivity.getContentResolver()
                                        inp = res_obj.openInputStream(d_uri)
                                        with open(tmp_p, "wb") as fo:
                                            buf = bytearray(8192)
                                            while True:
                                                n = inp.read(buf)
                                                if n <= 0:
                                                    break
                                                fo.write(bytes(buf[:n]))
                                        inp.close()
                                        Clock.schedule_once(lambda dt: open_register_split_crop_popup(tmp_p, tmp_p + "_crop.jpg", "teacher", _add_tch_pgs), 0.1)
                                except Exception:
                                    pass

                    activity.bind(on_activity_result=_on_t_res)
                    PythonActivity.mActivity.startActivityForResult(Intent(MediaStore.ACTION_IMAGE_CAPTURE), 9015)
                except Exception as err:
                    self.popup('Camera Error', str(err))

        btn_cam.bind(on_press=_cam_tch)
        btn_gal.bind(on_press=lambda x: select_multiple_images_cross_platform("Select Teacher Attendance Register", _add_tch_pgs))

        def _scan_teacher_reg(x):
            api_key = in_key.text.strip()
            if not api_key or not self._tch_att_pages:
                self.popup('Alert', 'Please add at least 1 Teacher Register photo first!')
                return
            st_lbl.text = 'Zoom-Scanning Teacher Names & Date Columns...'
            btn_scan.disabled = True
            pages_cp = list(self._tch_att_pages)
            day_num = now.day

            def _bg_tch_ocr():
                try:
                    import base64, json, io
                    from PIL import Image as PILImage

                    parts = []
                    prompt_t = (
                        f"This stitched image shows 4 Teacher Name blocks on the LEFT (Row 1 to Row 4) aligned horizontally with Date Columns 19 to 31 on the RIGHT (today is {today_str}, day {day_num}). "
                        f"Staff list from top to bottom: {json.dumps(staff_master)}. "
                        f"Step 1: Look at date column '{day_num}'. If column '{day_num}' is blank/Sunday, pick the RIGHTMOST filled date column that has entries (for example column '26'). "
                        "Step 2: Look carefully at EACH teacher's own horizontal 4-subrow band (आने का समय, हस्ताक्षर, जाने का समय, हस्ताक्षर) inside that target date column ONLY (do NOT mix text from the teacher above or below): "
                        " - 'Present': The teacher's own band contains a signature (in Hindi like 'अर्चना' or English like 'Govind Singh') and/or arrival/departure time (like 8:50, 3:00). "
                        " - 'On Training': The teacher's own band contains training/duty words like 'Training', 'Training at BRC', 'BRC', or 'Duty' (set leave_type='Training', ref_no=exact text). "
                        " - 'Absent': ONLY when the teacher's own band explicitly has leave letters ('CL', 'ML', 'CCL', 'EL') or a Leave Reference Number written inside it (do NOT mark Present teachers Absent just because the row above/below has CL). "
                        "Return ONLY JSON array: [{\"ehrms\": \"62456\", \"name\": \"DHARMENDRA KUMAR\", \"status\": \"Absent\", \"leave_type\": \"CL\", \"ref_no\": \"48212372\"}]"
                    )
                    parts.append({"text": prompt_t})

                    for p_im in pages_cp:
                        if p_im and os.path.exists(p_im):
                            with PILImage.open(p_im) as im_orig:
                                im_rgb = im_orig.convert('RGB')
                                w_img, h_img = im_rgb.size
                                # बाएँ पेज का शिक्षक नाम भाग (0% से 21%) और दाएँ पेज के केवल तारीख कॉलम 19-31 (50% से 74%) को जोड़ें
                                left_names = im_rgb.crop((0, 0, int(w_img * 0.21), h_img))
                                right_dates = im_rgb.crop((int(w_img * 0.50), 0, int(w_img * 0.74), h_img))
                                stitched = PILImage.new('RGB', (left_names.width + right_dates.width, h_img))
                                stitched.paste(left_names, (0, 0))
                                stitched.paste(right_dates, (left_names.width, 0))

                                buf_io = io.BytesIO()
                                stitched.save(buf_io, format='JPEG', quality=94)
                                b64_img = base64.b64encode(buf_io.getvalue()).decode('utf-8')
                                parts.append({"inline_data": {"mime_type": "image/jpeg", "data": b64_img}})

                    raw_t = self._call_gemini_vision_api(api_key, parts, timeout_sec=90)
                    ai_list = json.loads(raw_t)

                    def _update_preview_ui(dt):
                        merged = []
                        for stf in staff_master:
                            matched = None
                            for ai_r in ai_list:
                                if (stf['ehrms'] and stf['ehrms'] == str(ai_r.get('ehrms', '')).strip()) or (stf['name'][:7] in str(ai_r.get('name', '')).upper()):
                                    matched = ai_r
                                    break
                            merged.append({
                                'ehrms': stf['ehrms'],
                                'name': stf['name'],
                                'designation': stf['designation'],
                                'gender': stf['gender'],
                                'status': matched.get('status', 'Present') if matched else 'Present',
                                'leave_type': matched.get('leave_type', 'None') if matched else 'None',
                                'ref_no': matched.get('ref_no', '') if matched else ''
                            })
                        _render_editable_preview(merged)
                        btn_scan.disabled = False
                        st_lbl.text = 'Scan Complete! Verify Present / Absent / On Training below & click SAVE.'

                    Clock.schedule_once(_update_preview_ui, 0)
                except Exception as ex:
                    err_s = str(ex)
                    Clock.schedule_once(lambda dt: [setattr(btn_scan, 'disabled', False), self.popup('Scan Error', err_s)], 0)

            import threading
            threading.Thread(target=_bg_tch_ocr, daemon=True).start()

        btn_scan.bind(on_press=_scan_teacher_reg)

        def _save_verified_teacher_att(x):
            TCH_ATT_DB = 'Teacher_Daily_Attendance.xlsx'
            out_rows = []
            p_cnt, a_cnt, t_cnt = 0, 0, 0
            for rec, sp_st, sp_lv, in_ref in editable_rows_widgets:
                st_final = sp_st.text.strip()
                if st_final == 'Present':
                    p_cnt += 1
                    lv_final = '---'
                    rf_final = '---'
                elif st_final == 'On Training':
                    t_cnt += 1
                    lv_final = 'Training'
                    rf_final = in_ref.text.strip() or 'On Training / Duty'
                else:
                    a_cnt += 1
                    lv_final = sp_lv.text.strip()
                    rf_final = in_ref.text.strip() or '---'

                out_rows.append({
                    'Date': today_str,
                    'EHRMS ID': rec['ehrms'],
                    'Teacher Name': rec['name'],
                    'Designation': rec['designation'],
                    'Gender': rec['gender'],
                    'Status': st_final,
                    'Leave Type': lv_final,
                    'Reference Number': rf_final
                })

            if out_rows:
                df_new = pd.DataFrame(out_rows)
                if not os.path.exists(TCH_ATT_DB):
                    df_new.to_excel(TCH_ATT_DB, index=False)
                else:
                    df_old = pd.read_excel(TCH_ATT_DB, dtype=str)
                    kept = [dict(ro) for _, ro in df_old.iterrows() if str(ro.get('Date', '')).strip() != today_str]
                    pd.concat([pd.DataFrame(kept, columns=df_old.columns), df_new], ignore_index=True).to_excel(TCH_ATT_DB, index=False)

            self._cached_insp_stats = None
            self._cleanup_temp_scan_images(self._tch_att_pages)
            pop.dismiss()
            self.show_welcome(force_reload=True)

        btn_save_live.bind(on_press=_save_verified_teacher_att)
        pop.open()

    # 📅 📊 [MONTH-WISE DAILY ATTENDANCE REGISTER VIEWER & PDF PRINTER]
    def open_monthly_daily_attendance_log_viewer(self):
        from datetime import datetime
        now = datetime.today()
        is_mob = (kivy_platform != 'win')

        months_list = [
            '01 - January', '02 - February', '03 - March', '04 - April',
            '05 - May', '06 - June', '07 - July', '08 - August',
            '09 - September', '10 - October', '11 - November', '12 - December'
        ]
        curr_m_str = months_list[now.month - 1]
        years_list = [str(y) for y in range(now.year - 1, now.year + 2)]

        pl = BoxLayout(orientation='vertical', padding=dp(14) if is_mob else 16, spacing=dp(8))

        # ऊपर Month और Year चुनने का बार
        top_sel = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(42), spacing=dp(8))
        sp_m = CustomSpinner(text=curr_m_str, values=tuple(months_list), size_hint_x=0.38)
        sp_y = CustomSpinner(text=str(now.year), values=tuple(years_list), size_hint_x=0.24)
        sp_type = CustomSpinner(text='Students Daily Log', values=('Students Daily Log', 'Teachers Daily Log'), size_hint_x=0.38)
        top_sel.add_widget(sp_m)
        top_sel.add_widget(sp_y)
        top_sel.add_widget(sp_type)
        pl.add_widget(top_sel)

        # स्क्रॉल करने योग्य लाइव टेबल
        tbl_scroll = ScrollView(do_scroll_x=True, do_scroll_y=True, size_hint=(1, 1))
        tbl_grid = GridLayout(cols=7, spacing=(2, 2), size_hint_x=None, size_hint_y=None, padding=2)
        tbl_grid.bind(minimum_height=tbl_grid.setter('height'))
        tbl_scroll.add_widget(tbl_grid)
        pl.add_widget(tbl_scroll)

        lbl_tot = Label(text='Select Month & Year to view saved daily records.', color=(0.5, 1, 0.6, 1), bold=True, font_size=sp(12.5), size_hint_y=None, height=dp(26))
        pl.add_widget(lbl_tot)

        # नीचे के ऐक्शन बटन
        bot_row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44))
        btn_pdf = Button(text='PRINT MONTH PDF REGISTER', background_normal='', background_color=(0.85, 0.45, 0.0, 1), bold=True, font_size=sp(12))
        btn_cls = Button(text='CLOSE', size_hint_x=0.32, background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12))
        bot_row.add_widget(btn_pdf)
        bot_row.add_widget(btn_cls)
        pl.add_widget(bot_row)

        pop = Popup(
            title='Month-Wise Daily Attendance Register (View & Print)',
            content=pl,
            size_hint=(0.96, 0.88) if is_mob else (0.76, 0.84),
            auto_dismiss=False,
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_cls.bind(on_press=pop.dismiss)

        filtered_cache = {'rows': [], 'mode': 'student', 'month_name': '', 'year': ''}

        def _refresh_month_table(*args):
            tbl_grid.clear_widgets()
            m_code = sp_m.text.split('-')[0].strip()
            m_name = sp_m.text.split('-')[1].strip()
            y_str = sp_y.text.strip()
            mode_s = 'teacher' if 'Teacher' in sp_type.text else 'student'
            target_suffix = f"-{m_code}-{y_str}"

            filtered_cache['mode'] = mode_s
            filtered_cache['month_name'] = m_name
            filtered_cache['year'] = y_str
            filtered_cache['rows'] = []

            if mode_s == 'student':
                tbl_grid.cols = 6
                cw = [dp(95), dp(90), dp(85), dp(85), dp(95), dp(110)] if is_mob else [105, 95, 90, 90, 105, 130]
                hdrs = ['DATE', 'CLASS', 'BOYS PRES.', 'GIRLS PRES.', 'TOTAL PRES.', 'REMARKS']
            else:
                tbl_grid.cols = 7
                cw = [dp(90), dp(80), dp(140), dp(105), dp(80), dp(80), dp(125)] if is_mob else [95, 80, 150, 110, 80, 80, 130]
                hdrs = ['DATE', 'EHRMS ID', 'TEACHER NAME', 'DESIGNATION', 'STATUS', 'LEAVE TYPE', 'REF. NO.']

            tbl_grid.width = sum(cw)
            tbl_grid.cols_minimum = {i: cw[i] for i in range(len(cw))}

            for idx_h, h_t in enumerate(hdrs):
                lh = Label(text=h_t, bold=True, color=(1, 1, 1, 1), font_size=sp(11) if is_mob else 11, size_hint=(None, None), width=cw[idx_h], height=dp(34) if is_mob else 30)
                with lh.canvas.before:
                    Color(0.05, 0.25, 0.45, 1)
                    lh.r = Rectangle(size=lh.size, pos=lh.pos)
                lh.bind(size=lambda ins, val: setattr(ins.r, 'size', ins.size), pos=lambda ins, val: setattr(ins.r, 'pos', ins.pos))
                tbl_grid.add_widget(lh)

            db_path = 'Daily_Attendance_Log.xlsx' if mode_s == 'student' else 'Teacher_Daily_Attendance.xlsx'
            matched_rows = []
            if os.path.exists(db_path):
                try:
                    df_l = pd.read_excel(db_path, dtype=str)
                    for _, r in df_l.iterrows():
                        dt_v = str(r.get('Date', '')).strip()
                        if dt_v.endswith(target_suffix):
                            matched_rows.append(dict(r))
                except Exception:
                    pass

            # तारीख़ के अनुसार क्रमबद्ध (Sort) करें
            matched_rows.sort(key=lambda d: str(d.get('Date', '')))
            filtered_cache['rows'] = matched_rows

            row_h = dp(34) if is_mob else 30
            for r_i, rd in enumerate(matched_rows):
                bg_c = (0.20, 0.22, 0.25, 1) if r_i % 2 == 0 else (0.16, 0.18, 0.21, 1)
                if mode_s == 'student':
                    vals = [
                        rd.get('Date', ''), rd.get('Class', ''),
                        rd.get('Boys Present', '0'), rd.get('Girls Present', '0'),
                        rd.get('Total Present', '0'), 'Verified Scan'
                    ]
                else:
                    vals = [
                        rd.get('Date', ''), rd.get('EHRMS ID', ''),
                        rd.get('Teacher Name', ''), rd.get('Designation', ''),
                        rd.get('Status', ''), rd.get('Leave Type', '---'),
                        rd.get('Reference Number', '---')
                    ]
                for c_i, v_str in enumerate(vals):
                    lc = Label(text=str(v_str), color=(1, 1, 1, 1), font_size=sp(11) if is_mob else 11, size_hint=(None, None), width=cw[c_i], height=row_h)
                    with lc.canvas.before:
                        Color(*bg_c)
                        lc.r = Rectangle(size=lc.size, pos=lc.pos)
                    lc.bind(size=lambda ins, val: setattr(ins.r, 'size', ins.size), pos=lambda ins, val: setattr(ins.r, 'pos', ins.pos))
                    tbl_grid.add_widget(lc)

            lbl_tot.text = f"{m_name} {y_str}: Total {len(matched_rows)} Saved Daily Entries Found"

        sp_m.bind(text=_refresh_month_table)
        sp_y.bind(text=_refresh_month_table)
        sp_type.bind(text=_refresh_month_table)
        _refresh_month_table()

        def _print_monthly_daily_pdf(x):
            rows_p = filtered_cache['rows']
            if not rows_p:
                self.popup('No Data', f"No attendance records saved for {filtered_cache['month_name']} {filtered_cache['year']}!")
                return

            m_nm = filtered_cache['month_name']
            yr = filtered_cache['year']
            is_st = (filtered_cache['mode'] == 'student')
            out_pdf = f"{'Student' if is_st else 'Teacher'}_Daily_Log_{m_nm}_{yr}.pdf"

            try:
                from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
                from reportlab.lib.pagesizes import A4
                from reportlab.lib import colors
                from reportlab.lib.styles import ParagraphStyle
                
                doc = SimpleDocTemplate(out_pdf, pagesize=A4, rightMargin=20, leftMargin=20, topMargin=20, bottomMargin=20)
                story = []
                NAVY = colors.HexColor("#0A3663")
                st_h = ParagraphStyle('Mh', fontName=MY_PROJECT_FONT, fontSize=13, leading=16, textColor=NAVY, alignment=1)
                st_sub = ParagraphStyle('Ms', fontName=MY_PROJECT_FONT, fontSize=10, leading=13, textColor=colors.HexColor("#333333"), alignment=1)
                th = ParagraphStyle('Mth', fontName=MY_PROJECT_FONT, fontSize=9, leading=11, textColor=colors.white, alignment=1)
                td = ParagraphStyle('Mtd', fontName=MY_PROJECT_FONT, fontSize=8.5, leading=11, textColor=colors.black, alignment=1)

                story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA - WAZIRGANJ (BUDAUN)</b>", st_h))
                sub_t = f"MONTHLY {'STUDENT' if is_st else 'TEACHER'} DAILY ATTENDANCE REGISTER — {m_nm.upper()} {yr}"
                story.append(Paragraph(f"<b>{sub_t}</b>", st_sub))
                story.append(Spacer(1, 10))

                if is_st:
                    t_data = [[
                        Paragraph("<b>DATE</b>", th), Paragraph("<b>CLASS</b>", th),
                        Paragraph("<b>BOYS PRESENT</b>", th), Paragraph("<b>GIRLS PRESENT</b>", th),
                        Paragraph("<b>TOTAL PRESENT</b>", th)
                    ]]
                    for r in rows_p:
                        t_data.append([
                            Paragraph(str(r.get('Date', '')), td),
                            Paragraph(str(r.get('Class', '')), td),
                            Paragraph(str(r.get('Boys Present', '0')), td),
                            Paragraph(str(r.get('Girls Present', '0')), td),
                            Paragraph(f"<b>{r.get('Total Present', '0')}</b>", td)
                        ])
                    t_obj = Table(t_data, colWidths=[110, 110, 110, 110, 115])
                else:
                    t_data = [[
                        Paragraph("<b>DATE</b>", th), Paragraph("<b>EHRMS ID</b>", th),
                        Paragraph("<b>TEACHER NAME</b>", th), Paragraph("<b>DESIGNATION</b>", th),
                        Paragraph("<b>STATUS</b>", th), Paragraph("<b>LEAVE</b>", th),
                        Paragraph("<b>REF. NO.</b>", th)
                    ]]
                    for r in rows_p:
                        t_data.append([
                            Paragraph(str(r.get('Date', '')), td),
                            Paragraph(str(r.get('EHRMS ID', '')), td),
                            Paragraph(str(r.get('Teacher Name', '')), td),
                            Paragraph(str(r.get('Designation', '')), td),
                            Paragraph(f"<b>{r.get('Status', '')}</b>", td),
                            Paragraph(str(r.get('Leave Type', '---')), td),
                            Paragraph(str(r.get('Reference Number', '---')), td)
                        ])
                    t_obj = Table(t_data, colWidths=[68, 65, 130, 95, 62, 55, 80])

                t_obj.setStyle(TableStyle([
                    ('GRID', (0, 0), (-1, -1), 0.7, colors.HexColor("#555555")),
                    ('BACKGROUND', (0, 0), (-1, 0), NAVY),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('TOPPADDING', (0, 0), (-1, -1), 5),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 5)
                ]))
                story.append(t_obj)
                story.append(Spacer(1, 24))
                story.append(Paragraph("<b>Signature of Headmaster / In-Charge Teacher</b>", ParagraphStyle('Sg', fontName=MY_PROJECT_FONT, fontSize=9.5, alignment=2)))

                doc.build(story)
                open_file_cross_platform(out_pdf)
            except Exception as pe:
                self.popup('PDF Error', str(pe))

        btn_pdf.bind(on_press=_print_monthly_daily_pdf)
        pop.open()

    # 📊 [LIVE INSPECTION STATS ENGINE + TODAY'S ATTENDANCE & MDM + PDF]
    def _compute_live_inspection_stats(self):
        from datetime import datetime
        now = datetime.today()
        curr_yr = now.year if now.month >= 4 else (now.year - 1)
        curr_sess = f"{curr_yr}-{curr_yr+1}"
        today_dt_str = now.strftime('%d-%m-%Y')

        menu_chart_map = {
            0: 'Roti + Sabzi + Fruits',
            1: 'Rice + Daal',
            2: 'Tahri + Milk',
            3: 'Roti + Sabzi',
            4: 'Tahri',
            5: 'Rice + Daal',
            6: 'Sunday Holiday'
        }
        today_menu_str = menu_chart_map.get(now.weekday(), 'Regular MDM Menu')

        stats = {
            'session': curr_sess, 'today_date': today_dt_str, 'today_menu': today_menu_str,
            'today_present': 0, 'today_boys': 0, 'today_girls': 0, 'today_mdm': 0,
            'total': 0, 'boys': 0, 'girls': 0,
            'no_adh': 0, 'no_apr': 0, 'dbt_done': 0, 'staff': 0, 'smc': 0,
            'class_wise': {f'Class {i}': {'boys': 0, 'girls': 0, 'total': 0, 'pres_b': 0, 'pres_g': 0, 'pres_t': 0} for i in range(1, 6)}
        }

        tc_srs = self._get_tc_issued_sr_set() if hasattr(self, '_get_tc_issued_sr_set') else set()
        if os.path.exists(EXCEL_FILE):
            try:
                all_st = self._get_fast_excel_records(EXCEL_FILE)
                for r in all_st:
                    nm = str(r.get('NAME', '')).strip()
                    if not nm or nm.lower() in ['nan', 'none']:
                        continue

                    raw_sr = str(r.get('SR NO', '')).strip().split('.')[0].strip()
                    norm_sr = (raw_sr.lstrip('0') or '0') if raw_sr.isdigit() else raw_sr.upper()
                    if norm_sr and norm_sr in tc_srs:
                        continue

                    # STUDENT STATUS और STATUS दोनों कॉलम जांचें (Passed Out और TC बाहर करें)
                    st_stat1 = str(r.get('STUDENT STATUS', '')).strip().upper()
                    st_stat2 = str(r.get('STATUS', '')).strip().upper()
                    cls_raw = str(r.get('CLASS', '')).strip().upper()
                    combined_stat = f"{st_stat1} {st_stat2} {cls_raw}"
                    if any(k in combined_stat for k in ['PASSOUT', 'PASSED OUT', 'TC', 'LEFT', 'INACTIVE', 'DELETED']):
                        continue

                    if hasattr(self, '_is_student_active_in_session') and not self._is_student_active_in_session(r, curr_sess, tc_srs):
                        continue

                    stats['total'] += 1
                    gen = str(r.get('GENDER', '')).strip().lower()
                    is_girl = any(g in gen for g in ['girl', 'female', 'f'])
                    if is_girl:
                        stats['girls'] += 1
                    else:
                        stats['boys'] += 1

                    c_num = ''.join(filter(str.isdigit, cls_raw))
                    c_key = f"Class {c_num}" if c_num in ['1', '2', '3', '4', '5'] else ''
                    if c_key:
                        stats['class_wise'][c_key]['total'] += 1
                        if is_girl:
                            stats['class_wise'][c_key]['girls'] += 1
                        else:
                            stats['class_wise'][c_key]['boys'] += 1

                    adh = ''.join(filter(str.isdigit, str(r.get('ST Aadhaar NO', '')).split('.')[0]))
                    if len(adh) != 12:
                        stats['no_adh'] += 1
                    apr = ''.join(filter(str.isdigit, str(r.get('APAAR ID', '')).split('.')[0]))
                    if len(apr) != 12:
                        stats['no_apr'] += 1
            except Exception:
                pass

        # 1. Daily_Attendance_Log.xlsx से आज की Boys (Blue) और Girls (Red) उपस्थिति पढ़ना
        if os.path.exists('Daily_Attendance_Log.xlsx'):
            try:
                df_da = pd.read_excel('Daily_Attendance_Log.xlsx', dtype=str)
                b_sum, g_sum = 0, 0
                for _, rda in df_da.iterrows():
                    if str(rda.get('Date', '')).strip() == today_dt_str:
                        bp_v = int(float(str(rda.get('Boys Present', 0)).strip() or 0))
                        gp_v = int(float(str(rda.get('Girls Present', 0)).strip() or 0))
                        b_sum += bp_v
                        g_sum += gp_v
                        c_n = ''.join(filter(str.isdigit, str(rda.get('Class', ''))))
                        ck = f"Class {c_n}" if c_n in ['1', '2', '3', '4', '5'] else ''
                        if ck:
                            stats['class_wise'][ck]['pres_b'] = bp_v
                            stats['class_wise'][ck]['pres_g'] = gp_v
                            stats['class_wise'][ck]['pres_t'] = bp_v + gp_v
                if (b_sum + g_sum) > 0:
                    stats['today_boys'] = b_sum
                    stats['today_girls'] = g_sum
                    stats['today_present'] = b_sum + g_sum
                    stats['today_mdm'] = b_sum + g_sum
            except Exception:
                pass

        # 2. MDM_Database.xlsx से आज के MDM लाभार्थी अपडेट करना
        if os.path.exists('MDM_Database.xlsx'):
            try:
                df_m = pd.read_excel('MDM_Database.xlsx', dtype=str)
                curr_my = f"{now.strftime('%B')}-{now.year}".lower()
                today_d = str(now.day)
                for _, rm in df_m.iterrows():
                    my_v = str(rm.get('Month-Year', '')).strip().lower()
                    d_v = str(rm.get('Date', '')).split('.')[0].strip()
                    opt_v = str(rm.get('MDM Opted', '')).strip()
                    if my_v == curr_my and d_v == today_d and opt_v and opt_v.upper() not in ['HOLIDAY', 'NAN', 'NONE', '0', '']:
                        mo_s = opt_v.split('.')[0].strip()
                        if mo_s.isdigit():
                            stats['today_mdm'] = int(mo_s)
                        if stats['today_present'] == 0:
                            tp_s = str(rm.get('Total Present', '0')).split('.')[0].strip()
                            if tp_s.isdigit():
                                stats['today_present'] = int(tp_s)
            except Exception:
                pass

        if os.path.exists('DBT_Database.xlsx'):
            try:
                df_d = pd.read_excel('DBT_Database.xlsx', dtype=str)
                for _, rd in df_d.iterrows():
                    if str(rd.get('Year', '')).strip() == str(curr_yr):
                        st_p = str(rd.get('Payment Status', '')).lower()
                        if any(k in st_p for k in ['success', 'received']):
                            stats['dbt_done'] += 1
            except Exception:
                pass

        if os.path.exists('Staff_Database.xlsx'):
            try:
                df_s = pd.read_excel('Staff_Database.xlsx', dtype=str)
                stats['staff'] = sum(1 for _, rs in df_s.iterrows() if str(rs.get("TEACHER'S NAME", '')).strip().lower() not in ['', 'nan', 'none'])
            except Exception:
                pass

        if os.path.exists('SMC_Members_Database.xlsx'):
            try:
                df_smc = pd.read_excel('SMC_Members_Database.xlsx', dtype=str)
                stats['smc'] = sum(1 for _, rm in df_smc.iterrows() if str(rm.get('Member Name', '')).strip().lower() not in ['', 'nan', 'none'])
            except Exception:
                pass

        stats['staff_present'] = 0
        stats['staff_absent'] = 0
        stats['staff_training'] = 0
        stats['teacher_rows'] = []

        tch_db_candidates = [
            os.path.join(DATA_DIR, 'Teacher_Daily_Attendance.xlsx'),
            'Teacher_Daily_Attendance.xlsx'
        ]
        tch_db_path = next((p for p in tch_db_candidates if os.path.exists(p)), '')

        if tch_db_path:
            try:
                df_ta = pd.read_excel(tch_db_path, dtype=str)
                all_dates = [
                    str(r_d.get('Date', '')).strip()
                    for _, r_d in df_ta.iterrows()
                    if str(r_d.get('Date', '')).strip() and str(r_d.get('Date', '')).strip().lower() not in ['nan', 'none']
                ]
                target_t_dt = today_dt_str if today_dt_str in all_dates else (all_dates[-1] if all_dates else today_dt_str)
                for _, rta in df_ta.iterrows():
                    if str(rta.get('Date', '')).strip() == target_t_dt:
                        row_d = dict(rta)
                        stats['teacher_rows'].append(row_d)
                        st_low = str(row_d.get('Status', '')).strip().lower()
                        if st_low == 'present':
                            stats['staff_present'] += 1
                        elif 'train' in st_low or 'duty' in st_low:
                            stats['staff_training'] += 1
                        else:
                            stats['staff_absent'] += 1
            except Exception as te:
                print("Teacher Live Read Error:", str(te))
        return stats

    def generate_inspection_summary_pdf(self):
        from datetime import datetime
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors

        st = self._compute_live_inspection_stats()
        today_str = datetime.today().strftime('%d-%m-%Y')
        out_pdf = f"School_Inspection_Summary_{today_str.replace('-', '_')}.pdf"

        try:
            doc = SimpleDocTemplate(out_pdf, pagesize=A4, rightMargin=18, leftMargin=18, topMargin=18, bottomMargin=18)
            story = []

            NAVY = colors.HexColor("#0A3663")
            LIGHT_BG = colors.HexColor("#F2F7FB")
            h1 = ParagraphStyle('IH1', fontName='Helvetica-Bold', fontSize=16, leading=20, textColor=NAVY, alignment=1)
            h2 = ParagraphStyle('IH2', fontName='Helvetica-Bold', fontSize=10, leading=14, textColor=colors.black, alignment=1)
            th = ParagraphStyle('ITH', fontName='Helvetica-Bold', fontSize=8.5, leading=10.5, textColor=colors.white, alignment=1)
            tdb = ParagraphStyle('ITDB', fontName='Helvetica-Bold', fontSize=9, leading=11.5, textColor=colors.black, alignment=1)
            tdn = ParagraphStyle('ITDN', fontName='Helvetica', fontSize=9, leading=11.5, textColor=colors.black, alignment=1)

            story.append(Spacer(1, 8))
            story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h1))
            story.append(Paragraph(f"<b>SCHOOL INSPECTION AT-A-GLANCE REPORT  •  UDISE: 09191204201  •  DATE: {today_str}</b>", h2))
            story.append(Spacer(1, 14))

            # 1. Class-Wise Enrollment & Today's Boys/Girls Attendance Table
            cls_rows = [[
                Paragraph("<b>CLASS</b>", th),
                Paragraph("<b>ENR. BOYS</b>", th),
                Paragraph("<b>ENR. GIRLS</b>", th),
                Paragraph("<b>TOTAL ENR.</b>", th),
                Paragraph("<b>PRES. BOYS</b>", th),
                Paragraph("<b>PRES. GIRLS</b>", th),
                Paragraph("<b>TOTAL PRES.</b>", th)
            ]]
            for c_name in ['Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5']:
                cd = st['class_wise'][c_name]
                cls_rows.append([
                    Paragraph(c_name.upper(), tdb),
                    Paragraph(str(cd['boys']), tdn),
                    Paragraph(str(cd['girls']), tdn),
                    Paragraph(str(cd['total']), tdb),
                    Paragraph(str(cd['pres_b']), tdn),
                    Paragraph(str(cd['pres_g']), tdn),
                    Paragraph(str(cd['pres_t']), tdb)
                ])
            cls_rows.append([
                Paragraph("<b>GRAND TOTAL</b>", tdb),
                Paragraph(f"<b>{st['boys']}</b>", tdb),
                Paragraph(f"<b>{st['girls']}</b>", tdb),
                Paragraph(f"<b>{st['total']}</b>", tdb),
                Paragraph(f"<b>{st['today_boys']}</b>", tdb),
                Paragraph(f"<b>{st['today_girls']}</b>", tdb),
                Paragraph(f"<b>{st['today_present']}</b>", tdb)
            ])

            t_enr = Table(cls_rows, colWidths=[95, 76, 76, 80, 76, 76, 80])
            t_enr.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.8, colors.HexColor("#4A4A4A")),
                ('BACKGROUND', (0, 0), (-1, 0), NAVY),
                ('BACKGROUND', (0, -1), (-1, -1), LIGHT_BG),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6)
            ]))
            story.append(t_enr)
            story.append(Spacer(1, 16))

            # 2. Key Compliance, Today's Attendance & MDM Beneficiaries Summary
            att_perc = f"{(st['today_present'] / st['total'] * 100):.1f}%" if st['total'] > 0 else "0.0%"
            comp_rows = [
                [Paragraph("<b>INDICATOR / COMPLIANCE HEAD</b>", th), Paragraph("<b>CURRENT STATUS</b>", th)],
                [Paragraph(f"Today's Student Attendance ({today_str})", tdn), Paragraph(f"{st['today_present']} / {st['total']} Present (Boys: {st['today_boys']}, Girls: {st['today_girls']}) [{att_perc}]", tdb)],
                [Paragraph(f"Today's MDM Beneficiaries ({st['today_menu']})", tdn), Paragraph(f"{st['today_mdm']} Students Fed", tdb)],
                [Paragraph("Posted Teaching Staff (EHRMS Registered)", tdn), Paragraph(f"{st['staff']} Teachers", tdb)],
                [Paragraph("Constituted SMC Members", tdn), Paragraph(f"{st['smc']} Members", tdb)],
                [Paragraph(f"DBT Payment Received ({st['session']})", tdn), Paragraph(f"{st['dbt_done']} / {st['total']} Students", tdb)],
                [Paragraph("Students Pending Aadhaar Verification", tdn), Paragraph(f"{st['no_adh']} Students", tdb)],
                [Paragraph("Students Pending APAAR ID Generation", tdn), Paragraph(f"{st['no_apr']} Students", tdb)]
            ]
            t_comp = Table(comp_rows, colWidths=[310, 249])
            t_comp.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.8, colors.HexColor("#4A4A4A")),
                ('BACKGROUND', (0, 0), (-1, 0), NAVY),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6)
            ]))
            story.append(t_comp)
            story.append(Spacer(1, 14))
            
            # 3. Teacher Daily Attendance & Leave Reference Table
            if st.get('teacher_rows'):
                tch_hdr = [[
                    Paragraph("<b>EHRMS ID</b>", th),
                    Paragraph("<b>TEACHER NAME</b>", th),
                    Paragraph("<b>DESIGNATION</b>", th),
                    Paragraph("<b>GENDER</b>", th),
                    Paragraph("<b>STATUS</b>", th),
                    Paragraph("<b>LEAVE TYPE</b>", th),
                    Paragraph("<b>REFERENCE NO.</b>", th)
                ]]
                for tr in st['teacher_rows']:
                    tch_hdr.append([
                        Paragraph(str(tr.get('EHRMS ID', '')), tdn),
                        Paragraph(str(tr.get('Teacher Name', '')), tdb),
                        Paragraph(str(tr.get('Designation', '')), tdn),
                        Paragraph(str(tr.get('Gender', '')), tdn),
                        Paragraph(str(tr.get('Status', '')), tdb),
                        Paragraph(str(tr.get('Leave Type', '---')), tdn),
                        Paragraph(str(tr.get('Reference Number', '---')), tdn)
                    ])
                t_tch = Table(tch_hdr, colWidths=[60, 130, 95, 52, 72, 60, 90])
                t_tch.setStyle(TableStyle([
                    ('GRID', (0, 0), (-1, -1), 0.8, colors.HexColor("#4A4A4A")),
                    ('BACKGROUND', (0, 0), (-1, 0), NAVY),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('TOPPADDING', (0, 0), (-1, -1), 5),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 5)
                ]))
                story.append(t_tch)
            story.append(Spacer(1, 35))
            t_sig = Table(
                [
                    [Paragraph("________________________", tdb), Paragraph("________________________", tdb)],
                    [Paragraph("INSPECTING OFFICER SIGN", tdb), Paragraph("HEADMASTER SEAL & SIGNATURE", tdb)]
                ],
                colWidths=[279.5, 279.5]
            )
            t_sig.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
            story.append(t_sig)

            def _bg_insp(canvas, document):
                canvas.saveState()
                if os.path.exists(get_exe_safe_path("basic.png")):
                    canvas.drawImage(get_exe_safe_path("basic.png"), 18, 786, width=42, height=40, mask='auto')
                logo_p = get_exe_safe_path("logo.png")
                if os.path.exists(logo_p):
                    canvas.drawImage(logo_p, 535, 786, width=42, height=40, mask='auto')
                    canvas.saveState()
                    canvas.setFillAlpha(0.04)
                    canvas.drawImage(logo_p, 172, 296, width=250, height=250, mask='auto')
                    canvas.restoreState()
                canvas.restoreState()

            doc.build(story, onFirstPage=_bg_insp)
            self.popup('Inspection Report Ready', f"✅ School Inspection Summary PDF Generated!\nSaved: {out_pdf}")
            open_file_cross_platform(out_pdf)
        except Exception as ex:
            self.popup('Print Error', str(ex))
    
    # 💬 [ONE-CLICK WHATSAPP PARENT ALERT ENGINE]: अभिभावकों को तुरंत उपस्थिति / PTM संदेश भेजना
    def open_whatsapp_parent_alert_popup(self):
        is_mob = (kivy_platform != 'win')
        pl = BoxLayout(orientation='vertical', padding=dp(14) if is_mob else 18, spacing=dp(9))

        row_sr = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(42))
        in_sr = CustomText(hint_text='Enter Student SR No.', only_digits=True, multiline=False, size_hint_x=0.55)
        btn_fetch = Button(text='FETCH DETAILS', size_hint_x=0.45, background_normal='', background_color=(0.08, 0.42, 0.78, 1), bold=True, font_size=sp(12))
        row_sr.add_widget(in_sr); row_sr.add_widget(btn_fetch)
        pl.add_widget(row_sr)

        lbl_st = Label(text='Student: ---  |  Mobile: ---', color=(1, 1, 0.7, 1), bold=True, font_size=sp(12.5), size_hint_y=None, height=dp(26))
        pl.add_widget(lbl_st)

        sp_msg_type = CustomSpinner(
            text='Absentee Alert (अनुपस्थिति सूचना)',
            values=('Absentee Alert (अनुपस्थिति सूचना)', 'PTM Invitation (अभिभावक बैठक)', 'Aadhaar / APAAR Document Reminder', 'Custom Message'),
            size_hint_y=None,
            height=dp(42)
        )
        pl.add_widget(sp_msg_type)

        msg_box = TextInput(text='', multiline=True, size_hint_y=None, height=dp(95), font_size=sp(13))
        pl.add_widget(msg_box)

        row_act = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44))
        btn_send_wa = Button(text='💬 SEND ON WHATSAPP', background_normal='', background_color=(0.05, 0.60, 0.25, 1), bold=True, font_size=sp(12.5))
        btn_cls = Button(text='CLOSE', size_hint_x=0.4, background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12.5))
        row_act.add_widget(btn_send_wa); row_act.add_widget(btn_cls)
        pl.add_widget(row_act)

        pop = Popup(
            title='WhatsApp Parent Communication Hub',
            content=pl,
            size_hint=(0.94, 0.66) if is_mob else (0.52, 0.56),
            auto_dismiss=False,
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_cls.bind(on_press=pop.dismiss)

        st_holder = {'name': '', 'father': '', 'cls': '', 'mob': ''}

        def _build_template(m_type):
            from datetime import datetime
            today_d = datetime.today().strftime('%d-%m-%Y')
            nm = st_holder['name'] or 'Student'
            fn = st_holder['father'] or 'Guardian'
            cl = st_holder['cls'] or ''

            header_blk = (
                "🏫 *प्राथमिक विद्यालय पनौटा*\n"
                "📍 वज़ीरगंज, बदायूँ (उ.प्र.)\n"
                f"📅 दिनांक: *{today_d}*\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                f"आदरणीय *{fn}* जी,\n"
            )
            footer_blk = (
                "\n\n━━━━━━━━━━━━━━━━━━━━\n"
                "✍️ *प्रधानाध्यापक*\n"
                "प्राथमिक विद्यालय पनौटा (बदायूँ)"
            )

            if 'Absentee' in m_type:
                body = (
                    f"सादर अवगत कराना है कि आपका पाल्य:\n"
                    f"• *छात्र/छात्रा:* {nm}\n"
                    f"• *कक्षा:* {cl}\n\n"
                    f"आज विद्यालय में *अनुपस्थित* है। बच्चों की बेहतर पढ़ाई के लिए कृपया प्रतिदिन समय से विद्यालय भेजें।"
                )
            elif 'PTM' in m_type:
                body = (
                    f"आपके पाल्य *{nm}* (कक्षा: *{cl}*) की शैक्षणिक प्रगति पर चर्चा हेतु विद्यालय में *अभिभावक-शिक्षक बैठक (PTM)* आयोजित की गई है।\n\n"
                    f"कृपया बैठक में समय से अवश्य प्रतिभाग करें।"
                )
            elif 'Aadhaar' in m_type:
                body = (
                    f"आपके पाल्य *{nm}* (कक्षा: *{cl}*) की *APAAR ID* एवं *DBT सत्यापन* प्रक्रिया पूर्ण करने हेतु आवश्यक दस्तावेज़ लंबित हैं।\n\n"
                    f"कृपया छात्र/छात्रा के *आधार कार्ड* की छायाप्रति शीघ्र विद्यालय में जमा करा दें।"
                )
            else:
                body = f"आपके पाल्य *{nm}* (कक्षा: *{cl}*) के संबंध में आवश्यक सूचना:\n"

            return header_blk + body + footer_blk

        def _fetch_st_for_wa(x):
            sr_q = in_sr.text.strip()
            if not sr_q or not os.path.exists(EXCEL_FILE):
                self.popup('Alert', 'Please enter valid SR No.!'); return
            all_st = self._get_fast_excel_records(EXCEL_FILE)
            for r in all_st:
                if str(r.get('SR NO', '')).split('.')[0].strip() == sr_q:
                    st_holder['name'] = str(r.get('NAME', '')).strip().upper()
                    st_holder['father'] = str(r.get("FATHER'S NAME", '')).strip().upper()
                    st_holder['cls'] = str(r.get('CLASS', '')).strip()
                    st_holder['mob'] = ''.join(filter(str.isdigit, str(r.get('MOBILE NUMBER', '')).split('.')[0]))
                    lbl_st.text = f"{st_holder['name']} ({st_holder['cls']})  |  Mob: {st_holder['mob']}"
                    msg_box.text = _build_template(sp_msg_type.text)
                    return
            self.popup('Not Found', f'SR No. {sr_q} not found!')

        sp_msg_type.bind(text=lambda sp, tx: setattr(msg_box, 'text', _build_template(tx)) if st_holder['name'] else None)
        btn_fetch.bind(on_press=_fetch_st_for_wa)

        def _launch_whatsapp(x):
            mob = st_holder['mob']
            if len(mob) < 10:
                self.popup('Invalid Mobile', 'Valid 10-digit parent mobile number not found!')
                return
            import urllib.parse
            encoded_msg = urllib.parse.quote(msg_box.text.strip())
            wa_url = f"https://wa.me/91{mob[-10:]}?text={encoded_msg}"
            try:
                if kivy_platform == 'android':
                    from jnius import autoclass
                    PythonActivity = autoclass('org.kivy.android.PythonActivity')
                    Intent = autoclass('android.content.Intent')
                    Uri = autoclass('android.net.Uri')
                    PythonActivity.mActivity.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(wa_url)))
                else:
                    import webbrowser
                    webbrowser.open(wa_url)
                pop.dismiss()
            except Exception as ex:
                self.popup('WhatsApp Error', str(ex))

        btn_send_wa.bind(on_press=_launch_whatsapp)
        pop.open()

    def menu_nav(self, instance):
        if instance.text == 'HOME':
            self.show_welcome()
        elif instance.text in ['EXIT', 'LOGOUT']:
            self.logout_user_action()
        elif instance.text == 'STUDENT REGISTRATION': self.load_form()
        elif instance.text == 'STUDENT ID CARD': self.load_id_card_view()       
        elif instance.text == 'STUDENT ATTENDANCE': self.load_attendance_view()
        elif instance.text == 'MARKS ENTRY': self.load_marks_entry_view()
        elif instance.text == 'HEIGHT & WEIGHT': self.load_height_weight_view()
        elif instance.text == 'D.B.T.': self.load_dbt_view()
        elif instance.text == 'MDM': self.load_mdm_view()
        elif instance.text == 'STAFF DETAIL': self.load_staff_view()
        elif instance.text == 'TRANSFER CERTIFICATE': self.load_tc_view()
        elif instance.text == 'GRANT DETAILS': self.load_grant_details_view()
        elif instance.text == 'S.M.C. MEMBERS': self.load_smc_details_view()
        elif instance.text == 'COOK DETAILS': self.load_cook_details_view()
        elif instance.text == 'RESULTS': self.open_results_search_popup(None)
        elif instance.text == 'PHOTO GALLERY': self.load_photo_gallery_view()
        elif instance.text == 'GOOGLE DRIVE SYNC': self.open_google_drive_sync_popup()
        elif instance.text == 'BACKUP DATA': self.action_backup_all_data()
        elif instance.text == 'RESTORE DATA': self.action_restore_all_data()
        elif instance.text == 'APP UPDATE': self.open_app_update_popup()
        else:
            self.content_area.clear_widgets()
            with self.content_area.canvas.before: 
                Color(0.95, 0.95, 0.95, 1)
                self.c_bg = Rectangle(size=self.content_area.size, pos=self.content_area.pos)
            self.content_area.add_widget(Label(text=f'{instance.text} Module Layout Linked Successfully!', font_size=18, color=(0.2,0.2,0.2,1), halign='center'))
  
    def open_results_search_popup(self, instance):
        from kivy.core.window import Window
        from kivy.clock import Clock
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.textinput import TextInput
        from kivy.uix.button import Button
        from kivy.uix.label import Label
        from kivy.uix.popup import Popup
        from kivy.uix.spinner import Spinner
        from kivy.uix.widget import Widget
        import os
        import openpyxl

        is_mob = (kivy_platform != 'win')

        # मुख्य वर्टिकल बॉक्स लेआउट पैनल
        pl = BoxLayout(orientation='vertical', padding=(dp(15), dp(12)) if is_mob else (15, 12, 15, 12), spacing=dp(10) if is_mob else 10)
        
        # --- [विकल्प 1]: सिंगल छात्र का रिपोर्ट कार्ड पैनल ---
        lbl1 = Label(text='[OPTION 1] Enter Name or SR NO for Single Report Card:', color=(1,1,1,1), bold=True, font_size=sp(13) if is_mob else 13, size_hint_y=None, height=dp(26) if is_mob else 22, halign='left', valign='middle')
        lbl1.bind(size=lbl1.setter('text_size'))
        pl.add_widget(lbl1)
        
        search_input = TextInput(multiline=False, size_hint_y=None, height=dp(44) if is_mob else 34, halign='center', font_size=sp(15) if is_mob else 15, background_color=(0.95, 0.95, 0.95, 1), padding=[dp(8), dp(8)] if is_mob else (6, 6, 6, 6))
        pl.add_widget(search_input)
        
        btn_box = BoxLayout(spacing=dp(15) if is_mob else 15, size_hint_y=None, height=dp(44) if is_mob else 34)
        btn_find = Button(text='PRINT REPORT CARD', background_color=(0, 0.5, 0.1, 1), bold=True, font_size=sp(13) if is_mob else 14)
        btn_box.add_widget(btn_find)
        pl.add_widget(btn_box)
        
        # --- [विकल्प 2]: संपूर्ण क्लास का समेकित रिज़ल्ट (Excel + PDF) ---
        lbl2 = Label(text='[OPTION 2] Select Class for Full Class Consolidated (Excel + PDF):', color=(1,1,1,1), bold=True, font_size=sp(13) if is_mob else 13, size_hint_y=None, height=dp(26) if is_mob else 22, halign='left', valign='middle')
        lbl2.bind(size=lbl2.setter('text_size'))
        pl.add_widget(lbl2)
        
        class_spinner = Spinner(text='Class 3', values=('Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5'), size_hint_y=None, height=dp(44) if is_mob else 34, font_size=sp(14) if is_mob else 14, background_color=(0.05, 0.35, 0.6, 1))
        pl.add_widget(class_spinner)
        
        btn_class_box = BoxLayout(size_hint_y=None, height=dp(46) if is_mob else 34)
        btn_print_class = Button(text='⚡ DOWNLOAD EXCEL + PRINT REGISTER PDF ⚡', background_color=(0.85, 0.45, 0.0, 1), bold=True, font_size=sp(12) if is_mob else 13, halign='center', valign='middle')
        if is_mob:
            btn_print_class.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(10), None)))
        btn_class_box.add_widget(btn_print_class); pl.add_widget(btn_class_box)
        
        # 🛡️ [सटीक पैरेंट फिक्स]: क्लोज बटन को केवल एक बार मुख्य लेआउट 'pl' में जोड़ा गया है
        pl.add_widget(Widget(size_hint_y=None, height=dp(5) if is_mob else 5))
        btn_cancel = Button(text='CLOSE PANEL', background_color=(0.6, 0.1, 0.1, 1), bold=True, size_hint_y=None, height=dp(44) if is_mob else 34, font_size=sp(13) if is_mob else 14)
        pl.add_widget(btn_cancel)
        
        if is_mob:
            pop = Popup(title='Results Hub', content=pl, size_hint=(0.94, 0.68), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        else:
            pop = Popup(title='Results ', content=pl, size_hint=(None, None), size=(550, 370), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        
        def close_popup_and_clean_hook(ins):
            try: Window.unbind(on_key_down=keyboard_hook)
            except: pass
            pop.dismiss()
            
        btn_cancel.bind(on_press=close_popup_and_clean_hook)
        
                # 🎯 एक्शन 1: सिंगल छात्र रिपोर्ट कार्ड प्रिंट इंजन (Windows + Android क्रॉस-प्लेटफ़ॉर्म)
        def find_and_print_action():
            query = search_input.text.strip().lower().replace('.0', '')
            if not query:
                self.popup('Alert', 'Please enter a student name or SR NO!'); return
                
            student_file = 'Student_Database.xlsx'
            marks_file = 'Marks_Database.xlsx'
            if not os.path.exists(student_file):
                self.popup('File Error', f'Student Database file ({student_file}) not found!'); return
                
            try:
                st_df = pd.read_excel(student_file, dtype=str)
                matched_st_row = None

                for _, r_st in st_df.iterrows():
                    nm = str(r_st.get('NAME', '')).strip().lower()
                    sr = str(r_st.get('SR NO', '')).strip().replace('.0', '').lower()
                    if nm == query or sr == query:
                        matched_st_row = r_st
                        break
                    
                if matched_st_row is not None:
                    student_row = matched_st_row
                    sr_no_loaded = str(student_row.get('SR NO', '')).strip().replace('.0', '')
                    
                    self.current_report_student_profile = {
                        'NAME': str(student_row.get('NAME', '')).strip(), 'SR NO': sr_no_loaded, 'CLASS': str(student_row.get('CLASS', '')).strip(),
                        'GENDER': str(student_row.get('GENDER', '---')).strip(), "FATHER'S NAME": str(student_row.get("FATHER'S NAME", '')).strip(),
                        'DATE OF BIRTH': str(student_row.get('DATE OF BIRTH (DDMMYYYY)', '')).strip(), "MOTHER'S NAME": str(student_row.get("MOTHER'S NAME", '')).strip(),
                        'ST Aadhaar NO': str(student_row.get('ST Aadhaar NO', student_row.get('ST Aadhaar ID', '---'))).strip(), 'PEN NO': str(student_row.get('PEN NO', '---')).strip(), 'APAAR ID': str(student_row.get('APAAR ID', '---')).strip()
                    }
                    self.student_marks_summary = {}
                    
                    if os.path.exists(marks_file):
                        try:
                            m_df = pd.read_excel(marks_file, dtype=str)
                            for _, row in m_df.iterrows():
                                r_sr = str(row.get('SR No', row.get('SR NO', ''))).strip().replace('.0', '')
                                if r_sr != sr_no_loaded:
                                    continue
                                raw_exam = str(row.get('Exam Type', '')).strip().lower()
                                if 'satra' in raw_exam and '1' in raw_exam: exam_key = "ST1"
                                elif 'half' in raw_exam: exam_key = "HALF"
                                elif 'satra' in raw_exam and '2' in raw_exam: exam_key = "ST2"
                                elif 'annual' in raw_exam: exam_key = "ANNUAL"
                                else: continue
                                
                                subjects_to_check = ["Hindi", "English", "Maths", "Sanskrit", "Hamara ParivesH", "Art", "Naitik Shiksha", "Environment", "Work Experience", "Physical Education"]
                                for sub in subjects_to_check:
                                    db_sub_name = "EVS" if sub.upper() == "HAMARA PARIVESH" else sub
                                    o_val = str(row.get(f"{db_sub_name}_Oral", row.get(f"{db_sub_name.capitalize()}_Oral", '0'))).strip()
                                    w_val = str(row.get(f"{db_sub_name}_Written", row.get(f"{db_sub_name.capitalize()}_Written", '0'))).strip()
                                    o_num = int(float(o_val)) if o_val.replace('.','',1).isdigit() else 0
                                    w_num = int(float(w_val)) if w_val.replace('.','',1).isdigit() else 0
                                    self.student_marks_summary[f"{sub.upper()}_{exam_key}"] = o_num + w_num
                        except Exception as m_err: print("Marks Compilation Error:", str(m_err))
                    close_popup_and_clean_hook(None)
                    self.generate_student_report_card_pdf(None)
                else: self.popup('Not Found', f'Error: No student profile found matching "{search_input.text.strip()}"')
            except Exception as e: self.popup('Database Error', f'Error accessing database files: {str(e)}')

        # 🎯 एक्शन 2: संपूर्ण क्लासवाइज़ Excel डाउनलोड + सुव्यवस्थित प्रिंटर पीडीएफ रजिस्टर इंजन
        def print_classwise_excel_action():
            selected_class = class_spinner.text.strip()
            student_file = 'Student_Database.xlsx'
            marks_file = 'Marks_Database.xlsx'
            if not os.path.exists(student_file) or not os.path.exists(marks_file):
                self.popup('Database Alert', 'Database files are missing!'); return
            try:
                st_df = pd.read_excel(student_file, dtype=str)
                class_students_rows = []
                for _, r_st in st_df.iterrows():
                    if str(r_st.get('CLASS', '')).strip().lower() == selected_class.lower():
                        class_students_rows.append(dict(r_st))

                if not class_students_rows:
                    self.popup('No Data', f'No student data found for {selected_class}'); return
                
                is_c12 = any(x in selected_class.lower() for x in ['1', '2', 'one', 'two'])
                subs = ["HINDI", "ENGLISH", "MATHS"] if is_c12 else ["HINDI", "ENGLISH", "SANSKRIT", "MATHS", "HAMARA PARIVESH", "ART", "PHYSICAL EDUCATION", "ENVIRONMENT", "WORK EXPERIENCE", "NAITIK SHIKSHA"]
                max_subjects = len(subs)
                
                m_df = pd.read_excel(marks_file, dtype=str)
                all_marks_rows = [dict(r_m) for _, r_m in m_df.iterrows()]
                
                rows_list = []
                for st_row in class_students_rows:
                    sr = str(st_row.get('SR NO', '')).strip().replace('.0', '')
                    name = str(st_row.get('NAME', '')).strip().upper()
                    f_name = str(st_row.get("FATHER'S NAME", '')).strip().upper()
                    
                    student_total = 0
                    actual_active_subjects = 0
                    student_marks_dict = {"SR NO": sr, "STUDENT NAME": name, "FATHER NAME": f_name}
                    st_marks_rows = [rm for rm in all_marks_rows if str(rm.get('SR No', rm.get('SR NO', ''))).strip().replace('.0', '') == sr]
                    
                    for sub in subs:
                        sub_grand_total = 0
                        clean_sub_title = "EVS" if sub == "HAMARA PARIVESH" else sub.title()
                        
                        for m_row in st_marks_rows:
                            o_val = str(m_row.get(f"{clean_sub_title}_Oral", m_row.get(f"{sub}_Oral", '0'))).strip()
                            w_val = str(m_row.get(f"{clean_sub_title}_Written", m_row.get(f"{sub}_Written", '0'))).strip()
                            sub_grand_total += (int(float(o_val)) if o_val.replace('.','',1).isdigit() else 0) + (int(float(w_val)) if w_val.replace('.','',1).isdigit() else 0)
                            
                        student_marks_dict[sub] = sub_grand_total
                        if sub_grand_total > 0:
                            actual_active_subjects += 1
                        student_total += sub_grand_total
                    
                    if actual_active_subjects == 0: 
                        actual_active_subjects = max_subjects
                        
                    student_max_marks = actual_active_subjects * 100
                    
                    perc = (student_total / student_max_marks) * 100 if student_max_marks > 0 else 0
                    grade = 'A' if perc >= 91 else 'B' if perc>=76 else 'C' if perc>=56 else 'D' if perc>=41 else 'E'
                    status = "PASS" if perc >= 40 else "FAIL" if student_total > 0 else "ABSENT"
                    
                    student_marks_dict["GRAND TOTAL"] = f"{student_total} / {student_max_marks}"
                    student_marks_dict["PERCENTAGE"] = f"{perc:.1f}%"
                    student_marks_dict["GRADE"] = grade                    
                    student_marks_dict["STATUS"] = status
                    rows_list.append(student_marks_dict)

                # 📊 [पार्ट ए]: क्रॉस-प्लेटफ़ॉर्म OpenPyXL Excel एक्सपोर्ट इंजन (Windows + Android दोनों पर चलेगा)
                out_excel_filename = f"{selected_class.replace(' ', '_')}_Final_Result_2026.xlsx"
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = 'Consolidated Result'
                headers_excel = ["SR NO", "STUDENT NAME", "FATHER NAME"] + subs + ["GRAND TOTAL", "PERCENTAGE", "GRADE", "STATUS"]
                ws.append(headers_excel)
                for r_item in rows_list:
                    ws.append([r_item.get(h, '') for h in headers_excel])
                for col in ws.columns:
                    max_len = max(len(str(cell.value or '')) for cell in col)
                    col_letter = openpyxl.utils.get_column_letter(col[0].column)
                    ws.column_dimensions[col_letter].width = max(max_len + 3, 12)
                wb.save(out_excel_filename)

                # 📄 [पार्ट बी]: शासकीय लैंडस्केप रजिस्टर पीडीएफ इंजन लॉक
                from reportlab.lib.pagesizes import landscape, A4
                from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
                from reportlab.lib.styles import ParagraphStyle
                from reportlab.lib import colors
                
                out_pdf_filename = f"{selected_class.replace(' ', '_')}_Print_Register_2026.pdf"
                doc_pdf = SimpleDocTemplate(out_pdf_filename, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=15)
                pdf_story = []
                
                PURPLE_THEME = colors.HexColor("#3F2583")
                LIGHT_PURPLE = colors.HexColor("#F1EEF9")
                
                h_style_main = ParagraphStyle('H_M', fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=PURPLE_THEME, alignment=1)
                h_style_sub = ParagraphStyle('H_S', fontName='Helvetica-Bold', fontSize=10, leading=14, textColor=colors.black, alignment=1)
                th_style = ParagraphStyle('T_H_Reg', fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=colors.white, alignment=1)
                td_bold = ParagraphStyle('T_D_B', fontName='Helvetica-Bold', fontSize=8, leading=11, textColor=colors.black, alignment=1)
                td_norm = ParagraphStyle('T_D_N', fontName='Helvetica', fontSize=8, leading=11, textColor=colors.black, alignment=1)
                
                pdf_story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_style_main))
                pdf_story.append(Paragraph(f"<b>CONSOLIDATED MARKS REGISTER & TABULATION SHEET - {selected_class.upper()} (SESSION : 2025-2026)</b>", h_style_sub))
                pdf_story.append(Spacer(1, 12))
                
                reg_headers = [Paragraph("<b>SR NO</b>", th_style), Paragraph("<b>STUDENT NAME</b>", th_style), Paragraph("<b>FATHER NAME</b>", th_style)]
                for sub in subs: reg_headers.append(Paragraph(f"<b>{sub}</b>", th_style))
                reg_headers.extend([Paragraph("<b>TOTAL</b>", th_style), Paragraph("<b>PER%</b>", th_style), Paragraph("<b>GRADE</b>", th_style), Paragraph("<b>STATUS</b>", th_style)])
                
                reg_table_rows = [reg_headers]
                for idx, r_data in enumerate(rows_list, start=1):
                    row_cells = [Paragraph(str(r_data["SR NO"]), td_norm), Paragraph(str(r_data["STUDENT NAME"]), td_bold), Paragraph(str(r_data["FATHER NAME"]), td_norm)]
                    for sub in subs: row_cells.append(Paragraph(str(r_data[sub]), td_norm))
                    row_cells.extend([Paragraph(str(r_data["GRAND TOTAL"]), td_bold), Paragraph(str(r_data["PERCENTAGE"]), td_bold), Paragraph(f"<b>{r_data['GRADE']}</b>", td_bold), Paragraph(f"<font color='green'><b>{r_data['STATUS']}</b></font>" if r_data['STATUS']=="PASS" else f"<font color='red'><b>{r_data['STATUS']}</b></font>", td_bold)])
                    reg_table_rows.append(row_cells)
                
                w_reg_sr = 32
                w_reg_name = 110
                w_reg_fname = 110
                w_reg_sub = 38
                w_reg_tot = 60
                w_reg_per = 45
                w_reg_grd = 35
                w_reg_sts = 45
                col_w_list = [w_reg_sr, w_reg_name, w_reg_fname] + [w_reg_sub] * len(subs) + [w_reg_tot, w_reg_per, w_reg_grd, w_reg_sts]
                
                t_register = Table(reg_table_rows, colWidths=col_w_list, repeatRows=1)
                t_reg_style = [('GRID', (0,0), (-1,-1), 0.8, colors.HexColor("#595959")), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('BACKGROUND', (0,0), (-1,0), PURPLE_THEME), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('TOPPADDING', (0,0), (-1,-1), 5), ('BOTTOMPADDING', (0,0), (-1,-1), 5)]
                for i in range(1, len(reg_table_rows)):
                    if i % 2 == 0: t_reg_style.append(('BACKGROUND', (0, i), (-1, i), colors.HexColor("#F7F5FB")))
                t_register.setStyle(TableStyle(t_reg_style))
                pdf_story.append(t_register); pdf_story.append(Spacer(1, 40))
                
                sig_grid = [[Paragraph("________________________", td_bold), Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)], [Paragraph("CLASS TEACHER SIGN", td_bold), Paragraph("EXAM CONTROLLER", td_bold), Paragraph("PRINCIPAL SEAL & SIGN", td_bold)]]
                t_reg_sig = Table(sig_grid, colWidths=[188.3]*3)
                t_reg_sig.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'BOTTOM'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
                pdf_story.append(t_reg_sig)
                
                doc_pdf.build(pdf_story)
                close_popup_and_clean_hook(None)
                self.popup('Success Hub', f"Consolidated Ledgers Generated!\n💾 Excel Saved: {out_excel_filename}\n🖨️ PDF Register: {out_pdf_filename}")
                open_file_cross_platform(out_pdf_filename)
            except Exception as ex: self.popup('Export Error', f"Excel Compilation Failed: {str(ex)}")

        btn_find.bind(on_press=lambda x: find_and_print_action())
        btn_print_class.bind(on_press=lambda x: print_classwise_excel_action())
        
        # ✨ [विज़ुअल फ़ोकस चक्र इंजन]
        self.res_popup_focus_index = 0
        def update_button_colors():
            search_input.focus = (self.res_popup_focus_index == 0)
            class_spinner.focus = (self.res_popup_focus_index == 2)
            btn_find.background_color = (0, 0.9, 0.2, 1) if self.res_popup_focus_index == 1 else (0, 0.5, 0.1, 1)
            btn_print_class.background_color = (1.0, 0.6, 0.1, 1) if self.res_popup_focus_index == 3 else (0.85, 0.45, 0.0, 1)
            btn_cancel.background_color = (0.9, 0.2, 0.2, 1) if self.res_popup_focus_index == 4 else (0.6, 0.1, 0.1, 1)
            
        def keyboard_hook(window, key, scancode, codepoint, modifiers):
            if key == 13 or key == 271:
                if self.res_popup_focus_index == 0 or self.res_popup_focus_index == 1: find_and_print_action(); return True
                elif self.res_popup_focus_index == 2: class_spinner.is_open = True; return True
                elif self.res_popup_focus_index == 3: print_classwise_excel_action(); return True
                elif self.res_popup_focus_index == 4: close_popup_and_clean_hook(None); return True
            elif key == 27:
                close_popup_and_clean_hook(None); return True
            elif key == 9:
                self.res_popup_focus_index = (self.res_popup_focus_index + 1) % 5
                update_button_colors(); return True
            return False

        Window.bind(on_key_down=keyboard_hook)
        Clock.schedule_once(lambda dt: [setattr(search_input, 'focus', True), update_button_colors()], 0.05)
        pop.open()

        # ⌨️ 🚀 [अल्टीमेट ग्लोबल कीबोर्ड इंजन - शत-प्रतिशत छात्र सिंक]: ड्रॉपडाउन पॉपअप ट्रैप का 100% गारंटेड फिक्स
    def on_keyboard_down(self, window, key, scancode, codepoint, modifiers):
        if self.manager.current != 'dashboard' or self.current_view == 'welcome': 
            return False
        
        from kivy.uix.textinput import TextInput
        from kivy.uix.spinner import Spinner
        from kivy.uix.button import Button

        # 🎯 1. चालू स्क्रीन के अनुसार कड़ाई से सही मास्टर एरे कतार लोड करना
        master_arr = []
        curr_idx = 0
        
        if self.current_view == 'marks' and hasattr(self, 'marks_master_tabs'): master_arr = self.marks_master_tabs; curr_idx = self.marks_tab_index
        elif self.current_view == 'attendance' and hasattr(self, 'attendance_master_tabs'): master_arr = self.attendance_master_tabs; curr_idx = self.att_tab_index
        elif self.current_view == 'height_weight' and hasattr(self, 'hw_master_tabs'): master_arr = self.hw_master_tabs; curr_idx = self.hw_tab_index
        elif self.current_view == 'dbt' and hasattr(self, 'dbt_master_tabs'): master_arr = self.dbt_master_tabs; curr_idx = self.dbt_tab_index
        elif self.current_view == 'mdm' and hasattr(self, 'mdm_master_tabs'): master_arr = self.mdm_master_tabs; curr_idx = self.mdm_tab_index
        elif self.current_view == 'registration' and hasattr(self, 'reg_master_tabs'): master_arr = self.reg_master_tabs; curr_idx = self.reg_tab_index
        elif self.current_view == 'staff_registration' and hasattr(self, 'staff_master_tabs'): master_arr = self.staff_master_tabs; curr_idx = self.staff_tab_index
        elif self.current_view == 'tc_module' and hasattr(self, 'tc_master_tabs'): master_arr = self.tc_master_tabs; curr_idx = self.tc_tab_index
        
        # 🔗 [सत्र चयन कड़ाई से लॉक]: सत्र ड्रॉपडाउन को हर हाल में कतार की शुरुआत (Index 0) पर री-लॉक किया गया
        elif self.current_view == 'smc_details' and hasattr(self, 'smc_seq'):
            master_arr = []
            if hasattr(self, 'smc_session_spinner'): master_arr.append(self.smc_session_spinner)
            master_arr.extend(self.smc_seq)
            if not hasattr(self, 'smc_popup_focus_index') or self.smc_popup_focus_index is None: self.smc_popup_focus_index = 0
            curr_idx = self.smc_popup_focus_index
            
        elif self.current_view == 'cook_details' and hasattr(self, 'cook_seq'):
            master_arr = []
            if hasattr(self, 'cook_session_spinner'): master_arr.append(self.cook_session_spinner)
            master_arr.extend(self.cook_seq)
            if not hasattr(self, 'cook_popup_focus_index') or self.cook_popup_focus_index is None: self.cook_popup_focus_index = 0
            curr_idx = self.cook_popup_focus_index
            
        elif self.current_view == 'grant_details' and hasattr(self, 'grant_seq'):
            master_arr = []
            if hasattr(self, 'g_tx_type'): master_arr.append(self.g_tx_type)
            master_arr.extend(self.grant_seq)
            if not hasattr(self, 'grant_popup_focus_index') or self.grant_popup_focus_index is None: self.grant_popup_focus_index = 0
            curr_idx = self.grant_popup_focus_index
        else: 
            return False

        if not master_arr or curr_idx >= len(master_arr): 
            return False

        # 📑 2. [TAB / ENTER KEY LOGIC]: सीधे 'Tab' से ही अगला विजेट एक्टिवेट करने का मास्टर चक्र
        if key in (9, 13, 271): # 9 = Tab, 13/271 = Enter
            old_w = master_arr[curr_idx]
            old_type_str = str(type(old_w))
            
            # पुराने विजेट का चमकीला विज़ुअल फ़ोकस और बैकग्राउंड रंग साफ़ करना
            if hasattr(old_w, 'set_visual_focus'): old_w.set_visual_focus(False)
            if isinstance(old_w, TextInput) or 'TextInput' in old_type_str or 'CustomText' in old_type_str: old_w.background_color = (1, 1, 1, 1)
            
            # कर्सर आगे खिसकते ही पुराने ड्रॉपडाउन को कड़ाई से स्क्रीन से क्लोज करना
            if isinstance(old_w, Spinner) or 'Spinner' in old_type_str or 'CustomSpinner' in old_type_str:
                if hasattr(old_w, 'dismiss'): old_w.dismiss()
                elif hasattr(old_w, 'dropdown_uid') and old_w.dropdown_uid: old_w.dismiss()
                old_w.is_open = False

            # अगला इंडेक्स कैलकुलेट करना (Shift+Tab पर पीछे जाने की क्षमता सिंक)
            shift = -1 if 'shift' in modifiers else 1
            next_idx = (curr_idx + shift) % len(master_arr)
            
            while next_idx != curr_idx:
                w = master_arr[next_idx]
                if hasattr(w, 'disabled') and w.disabled:
                    next_idx = (next_idx - 1 if 'shift' in modifiers else next_idx + 1) % len(master_arr); continue
                break

            # एक्टिव इंडेक्स वेरिएबल को रीयल-टाइम अपडेट लॉक करना
            if self.current_view == 'marks': self.marks_tab_index = next_idx
            elif self.current_view == 'attendance': self.att_tab_index = next_idx
            elif self.current_view == 'height_weight': self.hw_tab_index = next_idx
            elif self.current_view == 'dbt': self.dbt_tab_index = next_idx
            elif self.current_view == 'mdm': self.mdm_tab_index = next_idx
            elif self.current_view == 'registration': self.reg_tab_index = next_idx
            elif self.current_view == 'staff_registration': self.staff_tab_index = next_idx
            elif self.current_view == 'tc_module': self.tc_tab_index = next_idx
            elif self.current_view == 'smc_details': self.smc_popup_focus_index = next_idx
            elif self.current_view == 'cook_details': self.cook_popup_focus_index = next_idx
            elif self.current_view == 'grant_details': self.grant_popup_focus_index = next_idx

            target_w = master_arr[next_idx]
            target_type_str = str(type(target_w))
            
            # 🟢 [स्टूडेंट विज़ुअल कड़क बॉर्डर इफ़ेक्ट]: कर्सर पहुँचते ही विज़ुअल फ़ोकस स्वतः ड्रा होगा
            if hasattr(target_w, 'set_visual_focus'): 
                target_w.set_visual_focus(True)
                
            if isinstance(target_w, Spinner) or 'Spinner' in target_type_str or 'CustomSpinner' in target_type_str:
                # ✨ [पॉपअप ट्रैप बाईपास फिक्स]: स्वतः ड्रॉपडाउन ओपनिंग कमांड को हटा दिया गया ताकि कर्सर कभी न फंसे (Bypass Mode Lock)
                if hasattr(target_w, 'focus'): target_w.focus = True
                target_w.is_open = False 
            elif isinstance(target_w, Button) or 'Button' in target_type_str or 'CustomButton' in target_type_str:
                target_w.state = 'down' # बटन विज़ुअली दबा हुआ हाइलाइट होगा
                if key in (13, 271) and "PHOTO" not in getattr(target_w, 'text', '').upper() and "CAPTURE" not in getattr(target_w, 'text', '').upper():
                    target_w.state = 'normal'
                    target_w.dispatch('on_press')
            else:
                target_w.background_color = (0.9, 1.0, 0.9, 1) # स्टूडेंट थीम चमकीला हरा बैकग्राउंड सक्रिय [image__oZa3T.png]
                target_w.focus = True
            return True
            
        # 📑 3. [UP / DOWN ARROW LOGIC]: अब एरो कीज़ दबाने पर बिना पॉपअप विंडो खोले सीधे मान रीयल-टाइम बदलेंगे!
        elif key in (273, 274, 275, 276): 
            tgt_widget = master_arr[curr_idx]
            tgt_type_str = str(type(tgt_widget))
            if isinstance(tgt_widget, Spinner) or 'Spinner' in tgt_type_str or 'CustomSpinner' in tgt_type_str:
                vals = tgt_widget.values
                s_idx = vals.index(tgt_widget.text) if tgt_widget.text in vals else -1
                shift_val = -1 if key in (273, 276) else 1
                new_s_idx = (s_idx + shift_val) % len(vals)
                tgt_widget.text = vals[new_s_idx] # सीधे मान लाइव बदलेंगे, कोई पॉपअप विंडो बीच में अड़ंगा नहीं डालेगी
                return True
            
            if isinstance(tgt_widget, Button): tgt_widget.state = 'normal'
            shift = -1 if key in (273, 276) else 1
            next_idx = (curr_idx + shift) % len(master_arr)
            
            if self.current_view == 'smc_details': self.smc_popup_focus_index = next_idx
            elif self.current_view == 'cook_details': self.cook_popup_focus_index = next_idx
            elif self.current_view == 'grant_details': self.grant_popup_focus_index = next_idx
            
            target_w = master_arr[next_idx]
            target_type_str = str(type(target_w))
            if hasattr(target_w, 'set_visual_focus'): target_w.set_visual_focus(True)
            if isinstance(target_w, TextInput) or 'TextInput' in target_type_str or 'CustomText' in target_type_str:
                target_w.background_color = (0.9, 1.0, 0.9, 1)
                target_w.focus = True
            return True
        return False

    def on_dob_type(self, instance, value):
        if len(value) == 8:
            words_value = date_to_words_eng(value)
            if words_value and 'DATE OF BIRTH (IN WORDS)' in self.fields: self.fields['DATE OF BIRTH (IN WORDS)'].text = words_value

    def _get_student_photo_filename(self):
        sr_val = self.fields['SR NO'].text.strip().replace('.0', '') if 'SR NO' in self.fields else ''
        nm_val = self.fields['NAME'].text.strip().replace(' ', '_') if 'NAME' in self.fields else ''
        clean_nm = ''.join(c for c in nm_val if c.isalnum() or c == '_')
        if sr_val:
            return f"{sr_val}.jpg"
        elif clean_nm:
            return f"Student_{clean_nm}.jpg"
        return "student_temp.jpg"

    def upload_photo_action(self, instance):
        def on_photo_picked(file_path):
            if file_path and os.path.exists(file_path):
                fname = self._get_student_photo_filename()
                dest_p = os.path.abspath(os.path.join(PHOTO_DIR, fname))
                comp_p = compress_image_under_30kb(file_path, dest_p, max_kb=28)
                self.selected_photo_path = comp_p
                self.photo_path_input.text = fname
                self.student_photo.source = comp_p
                self.student_photo.reload()

        select_file_cross_platform(
            "Select Student Photo",
            [("Image Files", "*.png *.jpg *.jpeg *.bmp")],
            on_photo_picked
        )

    def reset_all(self, instance):
        if hasattr(self, 'fields') and self.fields:
            for k, w in self.fields.items():
                if not isinstance(w, Spinner): w.text = ''
        if hasattr(self, 'photo_path_input'): self.photo_path_input.text = ''
        if hasattr(self, 'student_photo'): self.student_photo.source = get_exe_safe_path("logo.png") if os.path.exists(get_exe_safe_path("logo.png")) else ''
    
    def load_form(self):
        self.content_area.clear_widgets(); self.current_view = 'registration'
        is_mob = (kivy_platform != 'win')
        with self.content_area.canvas.before: 
            Color(0.93, 0.96, 0.99, 1); self.c_bg = Rectangle(size=self.content_area.size, pos=self.content_area.pos)
        self.content_area.bind(size=lambda ins, val: setattr(self.c_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.c_bg, 'pos', ins.pos))
        self.content_area.add_widget(Label(text='STUDENT PROFILE REGISTRATION', font_size=sp(18) if is_mob else 24, bold=True, color=(0,0,0,1), size_hint_y=None, height=dp(36) if is_mob else 45))
        
        form_body = BoxLayout(orientation='vertical' if is_mob else 'horizontal', spacing=dp(8) if is_mob else 15, padding=(5, 5, 5, 5))
        scroll = ScrollView(scroll_y=1, size_hint=(1, 0.72) if is_mob else (0.74, 1))
        grid = GridLayout(cols=1 if is_mob else 2, spacing=(dp(10), dp(10)) if is_mob else (15, 12), size_hint_y=None, padding=5)
        grid.bind(minimum_height=grid.setter('height'))
        
        self.fields_list = ['PEN NO', 'CATEGORY', 'APAAR ID', 'SR NO', 'ADDRESS', 'NAME', 'BANK IFSC CODE', "FATHER'S NAME", 'BANK NAME', "MOTHER'S NAME", 'A/C HOLDER NAME', 'GENDER', 'A/C NUMBER', 'DATE OF BIRTH (DDMMYYYY)', 'A/C HOLDER Aadhaar NUMBER', 'DATE OF BIRTH (IN WORDS)', 'SAME FAMILY', 'CLASS', 'ST Aadhaar NO', 'RELATION OF A/C HOLDER WITH STUDENT', 'FATHER Aadhaar NO', 'PRESENT TIME AVAILABILITY', 'MOTHER Aadhaar NO', 'ADMISSION DATE', "FATHER'S NAME AS PER STUDENT'S Aadhaar", 'CWSN (YES/NO)', 'MOBILE NUMBER']
        self.fields, self.inputs_list, self.reg_master_tabs = {}, [], []
        
        for f in self.fields_list:
            box = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(44) if is_mob else 40, spacing=5)
            lbl = Label(text=f, size_hint_x=0.44 if is_mob else 0.42, color=(0, 0, 0.4, 1), font_size=sp(12) if is_mob else 12, bold=True, halign='left', valign='middle')
            lbl.bind(size=lbl.setter('text_size'))
            box.add_widget(lbl)
            
            if f == 'CATEGORY':
                spin = CustomSpinner(text='General', values=('General', 'OBC', 'SC', 'ST'), size_hint_x=0.56 if is_mob else 0.58)
                self.fields[f] = spin; box.add_widget(spin); self.reg_master_tabs.append(spin)
            elif f == 'GENDER':
                spin = CustomSpinner(text='Boy', values=('Boy', 'Girl'), size_hint_x=0.56 if is_mob else 0.58)
                self.fields[f] = spin; box.add_widget(spin); self.reg_master_tabs.append(spin)
            elif f == 'CLASS':
                spin = CustomSpinner(text='Class 1', values=('Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5'), size_hint_x=0.56 if is_mob else 0.58)
                self.fields[f] = spin; box.add_widget(spin); self.reg_master_tabs.append(spin)
            elif f == 'RELATION OF A/C HOLDER WITH STUDENT':
                spin = CustomSpinner(text='Father', values=('Father', 'Mother', 'Other'), size_hint_x=0.56 if is_mob else 0.58)
                self.fields[f] = spin; box.add_widget(spin); self.reg_master_tabs.append(spin)
            elif f == 'SAME FAMILY':
                spin = CustomSpinner(text='No', values=('Yes', 'No'), size_hint_x=0.56 if is_mob else 0.58)
                spin.bind(text=self.on_same_family_toggle)
                self.fields[f] = spin; box.add_widget(spin); self.reg_master_tabs.append(spin)
            elif f in ['CWSN (YES/NO)', 'PRESENT TIME AVAILABILITY']:
                spin = CustomSpinner(text='No', values=('Yes', 'No'), size_hint_x=0.56 if is_mob else 0.58)
                self.fields[f] = spin; box.add_widget(spin); self.reg_master_tabs.append(spin)
            else:
                limit, only_dig = None, False
                if f == 'PEN NO': limit = 11; only_dig = True
                elif ('Aadhaar' in f or 'AADHAR' in f) and 'NAME' not in f.upper(): limit = 12; only_dig = True
                elif f == 'APAAR ID': limit = 12; only_dig = True
                elif f == 'SR NO': only_dig = True
                elif f == 'MOBILE NUMBER': limit = 10; only_dig = True
                elif f == 'DATE OF BIRTH (DDMMYYYY)' or f == 'ADMISSION DATE': limit = 10; only_dig = False

                if f in ['DATE OF BIRTH (DDMMYYYY)', 'ADMISSION DATE']:
                    db_box = BoxLayout(orientation='horizontal', size_hint_x=0.56 if is_mob else 0.58, spacing=2)
                    txt = CustomText(max_chars=limit, only_digits=only_dig, multiline=False)
                    if f == 'DATE OF BIRTH (DDMMYYYY)': txt.bind(text=self.on_dob_type)
                    btn_cal = Button(text='📅', size_hint_x=0.25 if is_mob else 0.22)
                    btn_cal.bind(on_press=lambda instance, target=txt: self.open_calendar_popup(target))
                    db_box.add_widget(txt); db_box.add_widget(btn_cal)
                    self.fields[f] = txt; self.inputs_list.append(txt); self.reg_master_tabs.append(txt); box.add_widget(db_box)
                else:
                    txt = CustomText(max_chars=limit, only_digits=only_dig, multiline=False, size_hint_x=0.56 if is_mob else 0.58)
                    if f == 'SR NO':
                        def auto_photo_mapper(instance, value):
                            if hasattr(self, 'photo_path_input') and value.strip():
                                self.photo_path_input.text = f"{value.strip()}.jpg"
                        txt.bind(text=auto_photo_mapper)
                    self.fields[f] = txt; self.inputs_list.append(txt); self.reg_master_tabs.append(txt); box.add_widget(txt)
            grid.add_widget(box)
        scroll.add_widget(grid)

        if is_mob:
            photo_panel = BoxLayout(orientation='horizontal', size_hint=(1, None), height=dp(145), padding=(dp(8), dp(6)), spacing=dp(12))
            self.student_photo = Image(source=get_exe_safe_path("logo.png") if os.path.exists(get_exe_safe_path("logo.png")) else '', size_hint=(None, None), size=(dp(110), dp(132)), allow_stretch=True, keep_ratio=False)
            photo_panel.add_widget(self.student_photo)
            right_cam_box = BoxLayout(orientation='vertical', spacing=dp(8), padding=(0, dp(4)))
            self.photo_path_input = CustomText(text='', hint_text='Photo filename', multiline=False, size_hint_y=None, height=dp(38))
            right_cam_box.add_widget(self.photo_path_input); self.reg_master_tabs.append(self.photo_path_input)
            b_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(38), spacing=dp(8))
            btn_upload = CustomButton(text='GALLERY', size_hint_x=None, width=dp(95), background_color=(0.2, 0.2, 0.2, 1), bold=True)
            btn_upload.bind(on_press=self.upload_photo_action)
            btn_cam = CustomButton(text='CAMERA', size_hint_x=None, width=dp(95), background_color=(0, 0.4, 0.6, 1), bold=True)
            btn_cam.bind(on_press=self.capture_live_camera_action)
            b_box.add_widget(btn_upload); b_box.add_widget(btn_cam); right_cam_box.add_widget(b_box)
            right_cam_box.add_widget(BoxLayout())
            photo_panel.add_widget(right_cam_box)
            form_body.add_widget(photo_panel); form_body.add_widget(scroll)
        else:
            photo_panel = BoxLayout(orientation='vertical', size_hint_x=0.26, padding=(10, 20, 10, 10), spacing=8)
            photo_panel.add_widget(Label(text='STUDENT PHOTO CONTROLLER', font_size=13, bold=True, color=(0,0,0,1), size_hint_y=None, height=22))
            self.student_photo = Image(source=get_exe_safe_path("logo.png") if os.path.exists(get_exe_safe_path("logo.png")) else '', size_hint=(None, None), size=(160, 180), pos_hint={'center_x': 0.5})
            photo_panel.add_widget(self.student_photo)
            self.photo_path_input = CustomText(text='', hint_text='Photo filename', multiline=False, size_hint_y=None, height=36)
            photo_panel.add_widget(self.photo_path_input); self.reg_master_tabs.append(self.photo_path_input)
            b_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=38, spacing=5)
            btn_upload = CustomButton(text='BROWSE', font_size=10, background_color=(0.2, 0.2, 0.2, 1), bold=True)
            btn_upload.bind(on_press=self.upload_photo_action)
            btn_cam = CustomButton(text='CAMERA', font_size=10, background_color=(0, 0.4, 0.6, 1), bold=True)
            btn_cam.bind(on_press=self.capture_live_camera_action)
            b_box.add_widget(btn_upload); b_box.add_widget(btn_cam); photo_panel.add_widget(b_box)
            photo_panel.add_widget(BoxLayout())
            form_body.add_widget(photo_panel); form_body.add_widget(scroll)

        self.content_area.add_widget(form_body)
        
        # --- 🎛️ निचला बटन पैनल (मोबाइल पर स्क्रॉल करने योग्य पट्टी ताकि कोई भी बटन न कटे) ---
        al = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 48, spacing=8, padding=(0, 5, 0, 0))
        if is_mob:
            al.size_hint_x = None
            al.bind(minimum_width=al.setter('width'))
        
        self.btn_save_reg = CustomButton(text='ADD/SAVE', background_color=(0.6, 0.05, 0.05, 1), bold=True, font_size=11, size_hint_x=None if is_mob else 1, width=dp(115))
        self.btn_save_reg.bind(on_press=self.save_data)
        
        self.btn_reset_reg = CustomButton(text='RESET', background_color=(0.0, 0.5, 0.1, 1), bold=True, font_size=11, size_hint_x=None if is_mob else 1, width=dp(100))
        self.btn_reset_reg.bind(on_press=self.reset_all)
        
        self.btn_search_reg = CustomButton(text='SEARCH', background_color=(0.5, 0.05, 0.5, 1), bold=True, font_size=11, size_hint_x=None if is_mob else 1, width=dp(110))
        self.btn_search_reg.bind(on_press=self.open_search_popup)
       
        self.btn_update_reg = CustomButton(text='UPDATE', background_color=(0.1, 0.4, 0.6, 1), bold=True, font_size=11, size_hint_x=None if is_mob else 1, width=dp(110))
        self.btn_update_reg.bind(on_press=self.save_data) 
        
        self.btn_print_reg = CustomButton(text='PRINT', background_color=(0.05, 0.3, 0.1, 1), bold=True, font_size=11, size_hint_x=None if is_mob else 1, width=dp(100))
        self.btn_print_reg.bind(on_press=self.generate_admission_form_pdf)
        
        # 📥 7. [नया विकल्प 1]: EXCEL FORMAT DOWNLOAD BUTTON
        self.btn_download_fmt = CustomButton(text='📥 DOWNLOAD FORMAT', background_color=(0.45, 0.45, 0.45, 1), bold=True, font_size=10.5, size_hint_x=None if is_mob else 1, width=dp(145))
        self.btn_download_fmt.bind(on_press=self.action_download_student_excel_format)
        
        # 📤 8. [नया विकल्प 2]: EXCEL DATA UPLOAD BUTTON
        self.btn_upload_excel = CustomButton(text='📤 UPLOAD FROM EXCEL', background_color=(0.35, 0.05, 0.55, 1), bold=True, font_size=10.5, size_hint_x=None if is_mob else 1, width=dp(155))
        self.btn_upload_excel.bind(on_press=self.action_upload_student_excel_database)

        # 🎓 9. [नया विकल्प 3]: CLASS PROMOTION BUTTON
        self.btn_promo_reg = CustomButton(text='CLASS PROMOTION', background_color=(0.55, 0.25, 0.70, 1), bold=True, font_size=10.5, size_hint_x=None if is_mob else 1, width=dp(145))
        self.btn_promo_reg.bind(on_press=self.open_class_promotion_popup)
        
        # 🖨️ 10. [नया विकल्प 4]: CLASS-WISE STUDENT LIST PDF BUTTON
        self.btn_class_list_pdf = CustomButton(text='🖨️ CLASS LIST PDF', background_color=(0.85, 0.45, 0.0, 1), bold=True, font_size=10.5, size_hint_x=None if is_mob else 1, width=dp(145))
        self.btn_class_list_pdf.bind(on_press=self.open_class_wise_student_pdf_popup)

        # क्रमानुसार सभी बटन्स को रो में सजाना
        al.add_widget(self.btn_save_reg)
        al.add_widget(self.btn_reset_reg)
        al.add_widget(self.btn_search_reg)
        al.add_widget(self.btn_update_reg)
        al.add_widget(self.btn_print_reg)
        al.add_widget(self.btn_download_fmt)
        al.add_widget(self.btn_upload_excel)
        al.add_widget(self.btn_promo_reg)
        al.add_widget(self.btn_class_list_pdf)
        
        if is_mob:
            btn_scroll = ScrollView(size_hint=(1, None), height=dp(52), do_scroll_x=True, do_scroll_y=False)
            btn_scroll.add_widget(al)
            self.content_area.add_widget(btn_scroll)
        else:
            self.content_area.add_widget(al)
        
        # कीबोर्ड टैब श्रृंखला में दोनों बटन्स को आखिरी कतार में हुक किया गया
        self.reg_master_tabs = self.reg_master_tabs + [self.btn_save_reg, self.btn_reset_reg, self.btn_search_reg, self.btn_update_reg, self.btn_print_reg, self.btn_download_fmt, self.btn_upload_excel, self.btn_promo_reg, self.btn_class_list_pdf]
        self.reg_tab_index = 0

    # 📥 [बैकएंड इंजन 1]: प्रवेश कक्षा सहित २७ कॉलम्स वाली ब्लैंक टेम्पलेट शीट (Windows + Android क्रॉस-प्लेटफ़ॉर्म)
    def action_download_student_excel_format(self, instance):
        import os, openpyxl
        TEMPLATE_FILE = 'Student_Upload_Template.xlsx'
        ordered_columns = [
            'SR NO', 'PEN NO', 'APAAR ID', 'NAME', "FATHER'S NAME", "MOTHER'S NAME",
            'DATE OF BIRTH (DDMMYYYY)', 'GENDER', 'CLASS AT ADMISSION', 'ST Aadhaar NO', 
            'FATHER Aadhaar NO', 'MOTHER Aadhaar NO', "FATHER'S NAME AS PER STUDENT'S Aadhaar",
            'MOBILE NUMBER', 'CATEGORY', 'BANK NAME', 'BANK IFSC CODE', 'A/C NUMBER', 
            'A/C HOLDER NAME', 'A/C HOLDER Aadhaar NUMBER', 'RELATION OF A/C HOLDER WITH STUDENT',
            'ADMISSION DATE', 'CWSN (YES/NO)', 'SAME FAMILY', 'PRESENT TIME AVAILABILITY', 
            'ADDRESS', 'DATE OF BIRTH (IN WORDS)'
        ]
        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.append(ordered_columns)
            wb.save(TEMPLATE_FILE)
            self.popup('Template Downloaded', f"✅ Template Generated successfully!\n\nFile Name: '{TEMPLATE_FILE}' saved in app data folder.")
            open_file_cross_platform(TEMPLATE_FILE)
        except Exception as e:
            self.popup('Export Failed', f"File Export Error:\n{str(e)}")

    def action_upload_student_excel_database(self, instance):
        import os, re

        def process_student_excel(file_path):
            if not file_path:
                return
            try:
                df_up = pd.read_excel(file_path, dtype=str)
                df_up.columns = [str(c).strip() for c in df_up.columns]
                
                if 'SR NO' not in df_up.columns or 'NAME' not in df_up.columns:
                    self.popup('Validation Error', "Invalid Excel Format! 'SR NO' and 'NAME' columns are required.")
                    return
                    
                df_up = df_up.dropna(subset=['SR NO'])
                df_up['SR NO'] = df_up['SR NO'].astype(str).str.strip().str.replace(r'\.0$', '', regex=True)
                df_up = df_up[df_up['SR NO'] != 'nan']
                
                if df_up.empty:
                    self.popup('Empty Sheet', 'No valid records found in the selected Excel sheet.'); return
                    
                MAX_CLASS_LIMIT = 5
                CURRENT_SESSION_YEAR = 2026
                
                for c in df_up.columns:
                    df_up[c] = df_up[c].astype(str).str.strip().str.replace('nan', '', case=False)
                    
                promoted_rows = []
                all_session_cols = set()
                
                for _, row in df_up.iterrows():
                    r_dict = dict(row)
                    
                    clean_adm_date = format_date_dd_mm_yyyy(r_dict.get('ADMISSION DATE', ''))
                    clean_dob_date = format_date_dd_mm_yyyy(r_dict.get('DATE OF BIRTH (DDMMYYYY)', ''))
                    
                    r_dict['ADMISSION DATE'] = clean_adm_date
                    r_dict['DATE OF BIRTH (DDMMYYYY)'] = clean_dob_date
                    
                    if clean_dob_date and not str(r_dict.get('DATE OF BIRTH (IN WORDS)', '')).strip():
                        r_dict['DATE OF BIRTH (IN WORDS)'] = date_to_words_eng(clean_dob_date)
                    
                    raw_adm_cls = r_dict.get('CLASS AT ADMISSION', '') or r_dict.get('CLASS', 'Class 1')
                    m_cls = re.search(r'(\d+)', str(raw_adm_cls))
                    clean_adm_cls = f"Class {m_cls.group(1)}" if m_cls else "Class 1"
                    r_dict['CLASS AT ADMISSION'] = clean_adm_cls
                    
                    curr_cls, sess_history = calculate_promoted_class_history(
                        clean_adm_date, clean_adm_cls, max_school_class=MAX_CLASS_LIMIT, target_session_start=CURRENT_SESSION_YEAR
                    )
                    
                    curr_status = str(r_dict.get('STUDENT STATUS', '')).strip()
                    if 'Left School with TC' not in curr_status:
                        r_dict['CLASS'] = curr_cls
                        r_dict['STUDENT STATUS'] = 'Active' if 'Passed Out' not in curr_cls else 'Passed Out'
                    
                    for s_col, s_val in sess_history.items():
                        r_dict[s_col] = s_val
                        all_session_cols.add(s_col)
                        
                    promoted_rows.append(r_dict)
                    
                df_processed = pd.DataFrame(promoted_rows)
                
                base_columns = [
                    'SR NO', 'PEN NO', 'APAAR ID', 'NAME', "FATHER'S NAME", "MOTHER'S NAME",
                    'DATE OF BIRTH (DDMMYYYY)', 'GENDER', 'CLASS AT ADMISSION', 'CLASS', 'STUDENT STATUS',
                    'TC NUMBER', 'TERMINATION DATE', 'TC REASON',
                    'ST Aadhaar NO', 'FATHER Aadhaar NO', 'MOTHER Aadhaar NO', "FATHER'S NAME AS PER STUDENT'S Aadhaar",
                    'MOBILE NUMBER', 'CATEGORY', 'BANK NAME', 'BANK IFSC CODE', 'A/C NUMBER', 
                    'A/C HOLDER NAME', 'A/C HOLDER Aadhaar NUMBER', 'RELATION OF A/C HOLDER WITH STUDENT',
                    'ADMISSION DATE', 'CWSN (YES/NO)', 'SAME FAMILY', 'PRESENT TIME AVAILABILITY', 
                    'ADDRESS', 'DATE OF BIRTH (IN WORDS)'
                ]
                sorted_session_cols = sorted(list(all_session_cols))
                final_columns = base_columns + sorted_session_cols
                
                if not os.path.exists(EXCEL_FILE):
                    for col in final_columns:
                        if col not in df_processed.columns: df_processed[col] = ""
                    df_processed[final_columns].to_excel(EXCEL_FILE, index=False)
                else:
                    df_old = pd.read_excel(EXCEL_FILE, dtype=str)
                    for c in df_old.columns:
                        df_old[c] = df_old[c].astype(str).str.strip().str.replace(r'\.0$', '', regex=True).str.replace('nan', '', case=False)
                    
                    df_old = df_old.drop(df_old[df_old['SR NO'].isin(df_processed['SR NO'])].index)
                    df_merged = pd.concat([df_old, df_processed], ignore_index=True)
                    
                    extra_old_sessions = [c for c in df_old.columns if c.startswith('SESSION_') and c not in final_columns]
                    all_ordered = base_columns + sorted(list(set(sorted_session_cols + extra_old_sessions)))
                    
                    for col in all_ordered:
                        if col not in df_merged.columns: df_merged[col] = ""
                    df_merged[all_ordered].to_excel(EXCEL_FILE, index=False)
                    
                self.popup('Auto-Promotion Success', f"🎉 {len(df_processed)} Students Uploaded & Promoted!\n\nSabhi bachhon ko Current Session (2026-27) ki sahi class me promote kar diya gaya hai.")
            except Exception as ex:
                self.popup('Upload Interrupted', f"Excel import crashed: {str(ex)}")

        select_file_cross_platform(
            "Select Student Excel File",
            [("Excel Files", "*.xlsx *.xls")],
            process_student_excel
        )

    def on_same_family_toggle(self, spinner, text):
        if text == 'Yes':
            is_mob = (kivy_platform != 'win')
            pl = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 15, spacing=dp(10) if is_mob else 10)
            pl.add_widget(Label(text="Enter Sibling's SR No / Admission No:", color=(1,1,1,1), bold=True, font_size=sp(14) if is_mob else 14))
            sib_in = CustomText(multiline=False, only_digits=True, size_hint_y=None, height=dp(44) if is_mob else 38)
            pl.add_widget(sib_in)
            btn_box = BoxLayout(spacing=dp(10) if is_mob else 10, size_hint_y=None, height=dp(44) if is_mob else 40)
            btn_link = Button(text='LINK FAMILY', background_color=(0,0.6,0.1,1), bold=True, font_size=sp(13) if is_mob else 14)
            btn_cancel = Button(text='CANCEL', background_color=(0.7,0.1,0.1,1), bold=True, font_size=sp(13) if is_mob else 14)
            btn_box.add_widget(btn_link); btn_box.add_widget(btn_cancel); pl.add_widget(btn_box)
            pop = Popup(title="Sibling Auto-Fill System", content=pl, size_hint=(0.92, 0.42) if is_mob else (0.6, 0.35))
            btn_cancel.bind(on_press=pop.dismiss)
            
            def link_sibling_action(instance):
                s_id = sib_in.text.strip()
                if s_id and os.path.exists(EXCEL_FILE):
                    try:
                        df = pd.read_excel(EXCEL_FILE, dtype=str)
                        if 'SR NO' in df.columns:
                            matched_row = None
                            for _, r_item in df.iterrows():
                                sr_clean = str(r_item.get('SR NO', '')).strip().replace('.0', '')
                                if sr_clean == str(s_id):
                                    matched_row = r_item
                                    break
                            if matched_row is not None:
                                shared_fields = ['ADDRESS', "FATHER'S NAME", 'BANK NAME', "MOTHER'S NAME", 'A/C HOLDER NAME', 'A/C NUMBER', 'BANK IFSC CODE', 'A/C HOLDER Aadhaar NUMBER', 'FATHER Aadhaar NO', 'MOTHER Aadhaar NO', 'MOBILE NUMBER', "FATHER'S NAME AS PER STUDENT'S Aadhaar", 'RELATION OF A/C HOLDER WITH STUDENT']
                                for f in shared_fields:
                                    if f in df.columns and f in self.fields:
                                        raw_val = str(matched_row.get(f, '')).strip()
                                        if raw_val.endswith('.0'):
                                            raw_val = raw_val[:-2]
                                        if raw_val.lower() == 'nan':
                                            raw_val = ""
                                        self.fields[f].text = raw_val
                                pop.dismiss()
                                self.popup('Success', f'Family linked! Records successfully copied from Sibling SR No: {s_id}')
                            else:
                                self.popup('Error', f'Sibling SR No: {s_id} not found in database!')
                        else:
                            self.popup('Data Error', 'Column "SR NO" missing from Excel database!')
                    except Exception as e:
                        self.popup('Error', str(e))
            btn_link.bind(on_press=link_sibling_action); pop.open()

    def capture_live_camera_action(self, instance):
        fname = self._get_student_photo_filename()
        dest_path = os.path.abspath(os.path.join(PHOTO_DIR, fname))

        if kivy_platform == 'win':
            try:
                import cv2
                cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                ret, frame = cap.read()
                cap.release()
                if ret:
                    raw_tmp = dest_path + ".win_raw.jpg"
                    cv2.imwrite(raw_tmp, frame)
                    def _after_st_crop(comp_p):
                        if os.path.exists(raw_tmp):
                            try:
                                os.remove(raw_tmp)
                            except Exception:
                                pass
                        self.selected_photo_path = comp_p
                        self.photo_path_input.text = fname
                        self.student_photo.source = comp_p
                        self.student_photo.reload()
                        self.popup('Camera System', f'Cropped Photo (<30KB) saved as {fname}!')
                    open_passport_crop_popup(raw_tmp, dest_path, _after_st_crop)
                else:
                    self.popup('Camera Error', 'Could not access the live webcam feed!')
            except Exception as e:
                self.popup('Error', str(e))
        else:
            def on_cam_ok(fp):
                self.selected_photo_path = fp
                self.photo_path_input.text = os.path.basename(fp)
                self.student_photo.source = fp
                self.student_photo.reload()
                self.popup('Camera System', f'Photo saved as {os.path.basename(fp)}!')

            capture_mobile_camera_safe(dest_path, on_cam_ok, self.popup)
   
    def open_calendar_popup(self, target_input):
        is_mob = (kivy_platform != 'win')
        pl = BoxLayout(orientation='vertical', padding=dp(10) if is_mob else 10, spacing=dp(8) if is_mob else 10)
        selectors = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(44) if is_mob else 40, spacing=dp(6) if is_mob else 5)
        month_spin = Spinner(text='January', values=('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'), font_size=sp(14) if is_mob else 14)
        year_spin = Spinner(text='2026', values=[str(x) for x in range(2010, 2036)], font_size=sp(14) if is_mob else 14)
        selectors.add_widget(month_spin); selectors.add_widget(year_spin); pl.add_widget(selectors)
        
        days_grid = GridLayout(cols=7, size_hint_y=None, height=dp(30) if is_mob else 30, spacing=2)
        for dh in ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa']:
            days_grid.add_widget(Label(text=dh, bold=True, color=(1,1,0,1), font_size=sp(13) if is_mob else 13))
        pl.add_widget(days_grid)
        
        grid = GridLayout(cols=7, spacing=dp(5) if is_mob else 5)
        pop = Popup(title='Select Date Hub', content=pl, size_hint=(0.94, 0.72) if is_mob else (0.6, 0.65))
        months_dict = {'January':'01','February':'02','March':'03','April':'04','May':'05','June':'06','July':'07','August':'08','September':'09','October':'10','November':'11','December':'12'}
        
        for d in range(1, 32):
            btn_d = Button(text=str(d), background_color=(0.05, 0.45, 0.2, 1), font_size=sp(14) if is_mob else 14, bold=True)
            def select_date_click(ins, day_num=d):
                m_code = months_dict[month_spin.text]
                target_input.text = f"{day_num:02d}-{m_code}-{year_spin.text}"
                pop.dismiss()
            btn_d.bind(on_press=select_date_click); grid.add_widget(btn_d)
            
        pl.add_widget(grid)
        btn_close = Button(text='CLOSE', size_hint_y=None, height=dp(44) if is_mob else 40, background_color=(0.7,0,0,1), bold=True, font_size=sp(14) if is_mob else 14)
        btn_close.bind(on_press=pop.dismiss); pl.add_widget(btn_close); pop.open()

    def open_search_popup(self, instance):
        from kivy.core.window import Window
        from kivy.clock import Clock
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.textinput import TextInput
        from kivy.uix.button import Button
        from kivy.uix.label import Label
        from kivy.uix.popup import Popup

        is_mob = (kivy_platform != 'win')

        # 1. मुख्य इनर लेआउट
        pl = BoxLayout(orientation='vertical', padding=(dp(15), dp(12)) if is_mob else (22, 12, 22, 12), spacing=dp(12) if is_mob else 12)
        
        # मुख्य हेडिंग
        heading_label = Label(
            text='Enter Student Name or SR NO to Search:', 
            color=(1, 1, 1, 1), 
            bold=True, 
            font_size=sp(14) if is_mob else 13,
            size_hint_y=None,
            height=dp(28) if is_mob else 22
        )
        pl.add_widget(heading_label)
        
        # इनपुट बॉक्स
        search_input = TextInput(
            multiline=False, 
            size_hint_y=None, 
            height=dp(44) if is_mob else 34, 
            halign='center', 
            font_size=sp(15) if is_mob else 14,
            background_color=(0.95, 0.95, 0.95, 1),
            padding=[dp(8), dp(8)] if is_mob else (6, 6, 6, 6)
        )
        pl.add_widget(search_input)

                # बटन्स कतार
        btn_box = BoxLayout(spacing=dp(15) if is_mob else 15, size_hint_y=None, height=dp(44) if is_mob else 34)
        btn_find = Button(text='FIND', background_color=(0, 0.5, 0.1, 1), bold=True, font_size=sp(14) if is_mob else 14)
        btn_cancel = Button(text='CANCEL', background_color=(0.6, 0.1, 0.1, 1), bold=True, font_size=sp(14) if is_mob else 14)
        btn_box.add_widget(btn_find); btn_box.add_widget(btn_cancel); pl.add_widget(btn_box)
        
        if is_mob:
            pop = Popup(
                title='Search Student Database Panel', 
                content=pl, 
                size_hint=(0.94, 0.42),
                auto_dismiss=False,
                background='', 
                background_color=(0.14, 0.14, 0.14, 0.98)
            )
        else:
            pop = Popup(
                title='Search Student Database Panel', 
                content=pl, 
                size_hint=(None, None), 
                size=(500, 200),
                auto_dismiss=False,
                background='', 
                background_color=(0.14, 0.14, 0.14, 0.98)
            )
        
        def close_popup_and_clean_hook(ins):
            try: Window.unbind(on_key_down=keyboard_hook)
            except: pass
            pop.dismiss()
            
        btn_cancel.bind(on_press=close_popup_and_clean_hook)
        
        # 🔄 कोर सर्च और मल्टी-स्टूडेंट लिस्ट चयन इंजन (Windows + Android दोनों के लिए सुरक्षित)
        def find_action(ins):
            query = search_input.text.strip().lower()
            if not query: 
                self.popup('Alert', 'Please enter a search query!'); return
                
            if not os.path.exists(EXCEL_FILE): 
                self.popup('File Error', f'Excel database file ({EXCEL_FILE}) not found!'); return

            def _load_selected_student(row, r_index_val, df_cols):
                self.current_loaded_index = [r_index_val]
                for f in self.fields_list:
                    if f in df_cols and f in self.fields: 
                        val = row.get(f, '')
                        if pd.notna(val) and str(val).lower() != 'nan':
                            clean_v = str(val).replace('.0', '').strip()
                            if 'DATE' in f.upper() and 'WORDS' not in f.upper():
                                clean_v = format_date_dd_mm_yyyy(clean_v)
                            self.fields[f].text = clean_v
                        else:
                            self.fields[f].text = ""
                            
                dob_loaded = self.fields['DATE OF BIRTH (DDMMYYYY)'].text.strip()
                if dob_loaded and not self.fields['DATE OF BIRTH (IN WORDS)'].text.strip():
                    self.fields['DATE OF BIRTH (IN WORDS)'].text = date_to_words_eng(dob_loaded)

                sr_no_loaded = str(row.get('SR NO', '')).strip().replace('.0', '')
                photo_found = False
                for folder in [PHOTO_DIR, os.getcwd()]:
                    for ext in ['.jpg', '.jpeg', '.png', '.bmp']:
                        photo_path = os.path.join(folder, f"{sr_no_loaded}{ext}")
                        if os.path.exists(photo_path):
                            self.student_photo.source = photo_path
                            self.student_photo.reload()
                            self.photo_path_input.text = f"{sr_no_loaded}{ext}"
                            photo_found = True; break
                    if photo_found: break
                
                if not photo_found:
                    self.student_photo.source = get_exe_safe_path("logo.png") if os.path.exists(get_exe_safe_path("logo.png")) else ''
                    self.student_photo.reload()
                    self.photo_path_input.text = ''

                tc_srs = self._get_tc_issued_sr_set()
                norm_s = (sr_no_loaded.lstrip('0') or '0') if sr_no_loaded.isdigit() else sr_no_loaded.upper()
                st_flag = str(row.get('STATUS', 'ACTIVE')).strip().upper()
                if norm_s in tc_srs or st_flag == 'TC':
                    status_badge = "STATUS: INACTIVE (TC ISSUED)"
                elif st_flag in ['PASSED OUT', 'PASSOUT', 'INACTIVE', 'LEFT']:
                    status_badge = f"STATUS: INACTIVE ({st_flag})"
                else:
                    status_badge = "STATUS: ACTIVE STUDENT"

                alert_pl = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 15, spacing=dp(10) if is_mob else 10)
                lbl_ok = Label(text=f'Record for SR NO {sr_no_loaded} loaded successfully!\n[{status_badge}]', bold=True, color=(1,1,1,1), font_size=sp(14) if is_mob else 14, halign='center')
                lbl_ok.bind(size=lbl_ok.setter('text_size'))
                alert_pl.add_widget(lbl_ok)
                btn_ok = Button(text='OK', background_color=(0, 0.6, 0.1, 1), bold=True, size_hint_y=None, height=dp(42) if is_mob else 36, font_size=sp(14) if is_mob else 14)
                alert_pl.add_widget(btn_ok)
                
                if is_mob:
                    alert_pop = Popup(title='System Notification', content=alert_pl, size_hint=(0.90, 0.32), auto_dismiss=False, background='', background_color=(0.15, 0.15, 0.15, 0.98))
                else:
                    alert_pop = Popup(title='System Notification', content=alert_pl, size_hint=(None, None), size=(450, 150), auto_dismiss=False, background='', background_color=(0.15, 0.15, 0.15, 0.98))
                
                def dismiss_alert(x):
                    try: Window.unbind(on_key_down=alert_keyboard_hook)
                    except: pass
                    alert_pop.dismiss()
                btn_ok.bind(on_press=dismiss_alert)

                def alert_keyboard_hook(window, key, scancode, codepoint, modifiers):
                    if key == 13 or key == 271:
                        dismiss_alert(None); return True
                    return False
                    
                Window.bind(on_key_down=alert_keyboard_hook)
                alert_pop.open()
            
            try:
                all_students = self._get_fast_excel_records(EXCEL_FILE)
                matches = []
                q_sr = query.replace('.0', '').strip()

                for r_idx, r_item in enumerate(all_students):
                    r_name = str(r_item.get('NAME', '')).strip().lower()
                    r_sr = str(r_item.get('SR NO', '')).strip().replace('.0', '').lower()
                    if r_sr == q_sr or (query and query in r_name):
                        matches.append((r_idx, r_item))
                    
                if not matches:
                    self.popup('Not Found', f'Error: No student found matching "{search_input.text.strip()}"')
                    return

                close_popup_and_clean_hook(None)
                excel_cols = list(all_students[0].keys()) if all_students else []

                # यदि केवल 1 छात्र मिला है तो सीधे लोड करें
                if len(matches) == 1:
                    _load_selected_student(matches[0][1], matches[0][0], excel_cols)
                    return

                # एक ही नाम के एक से अधिक छात्र होने पर चयन सूची दिखाएं
                sel_pl = BoxLayout(orientation='vertical', padding=dp(12) if is_mob else 15, spacing=dp(8))
                sel_pl.add_widget(Label(
                    text=f'{len(matches)} students found for "{search_input.text.strip().upper()}". Tap to select:',
                    color=(1, 1, 0.7, 1),
                    bold=True,
                    font_size=sp(13) if is_mob else 13,
                    size_hint_y=None,
                    height=dp(30)
                ))

                sc = ScrollView(do_scroll_x=False, do_scroll_y=True)
                list_grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None, padding=(dp(2), dp(2)))
                list_grid.bind(minimum_height=list_grid.setter('height'))

                btn_sel_cancel = Button(
                    text='CANCEL',
                    size_hint_y=None,
                    height=dp(42) if is_mob else 36,
                    background_color=(0.75, 0.15, 0.15, 1),
                    bold=True
                )

                pop_sel = Popup(
                    title='Select Matching Student',
                    content=sel_pl,
                    size_hint=(0.94, 0.68) if is_mob else (0.55, 0.60),
                    auto_dismiss=False,
                    background='',
                    background_color=(0.14, 0.14, 0.14, 0.98)
                )
                btn_sel_cancel.bind(on_press=pop_sel.dismiss)

                for m_idx, m_row in matches:
                    m_sr = str(m_row.get('SR NO', '')).strip().replace('.0', '')
                    m_nm = str(m_row.get('NAME', '')).strip().upper()
                    m_fn = str(m_row.get("FATHER'S NAME", '')).strip().upper()
                    m_cl = str(m_row.get('CLASS', '')).strip()

                    btn_item = Button(
                        text=f"SR: {m_sr}  |  {m_nm}\nFather: {m_fn}  |  Class: {m_cl}",
                        size_hint_y=None,
                        height=dp(58) if is_mob else 52,
                        background_color=(0.08, 0.35, 0.62, 1),
                        bold=True,
                        font_size=sp(13) if is_mob else 13,
                        halign='left',
                        valign='middle'
                    )
                    btn_item.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(16), None)))

                    def _on_pick_st(b_inst, sel_r=m_row, sel_i=m_idx):
                        pop_sel.dismiss()
                        _load_selected_student(sel_r, sel_i, excel_cols)

                    btn_item.bind(on_press=_on_pick_st)
                    list_grid.add_widget(btn_item)

                sc.add_widget(list_grid)
                sel_pl.add_widget(sc)
                sel_pl.add_widget(btn_sel_cancel)
                pop_sel.open()
                    
            except Exception as e:
                self.popup('Database Error', f'Error reading excel: {str(e)}')

        btn_find.bind(on_press=find_action)

        # ⌨️ [मास्टर कीबोर्ड ट्रैकर]: विज़ुअल Color रिस्पॉन्स इंजन
        self.popup_focus_index = 0  # 0 = Input, 1 = FIND, 2 = CANCEL
        
        def update_button_colors():
            if self.popup_focus_index == 0:
                search_input.focus = True
                btn_find.background_color = (0, 0.5, 0.1, 1)    # सामान्य हरा
                btn_cancel.background_color = (0.6, 0.1, 0.1, 1) # सामान्य लाल
            elif self.popup_focus_index == 1:
                search_input.focus = False
                btn_find.background_color = (0, 0.9, 0.2, 1)    # चमकीला हरा
                btn_cancel.background_color = (0.6, 0.1, 0.1, 1)
            elif self.popup_focus_index == 2:
                search_input.focus = False
                btn_find.background_color = (0, 0.5, 0.1, 1)
                btn_cancel.background_color = (1, 0, 0, 1)      # चमकीला लाल

        def keyboard_hook(window, key, scancode, codepoint, modifiers):
            if key == 13 or key == 271: # Enter / Numpad Enter
                if self.popup_focus_index == 0 or self.popup_focus_index == 1:
                    find_action(None); return True
                elif self.popup_focus_index == 2:
                    close_popup_and_clean_hook(None); return True
            elif key == 9: # Tab की
                self.popup_focus_index = (self.popup_focus_index + 1) % 3
                update_button_colors(); return True
            return False

        Window.bind(on_key_down=keyboard_hook)
        Clock.schedule_once(lambda dt: [setattr(search_input, 'focus', True), update_button_colors()], 0.05)
        
        pop.open()

    def save_data(self, instance):
        import shutil
        import os, re
        pass
        
        sr_no_val = self.fields['SR NO'].text.strip()
        pen_val = self.fields['PEN NO'].text.strip()
        apaar_val = self.fields['APAAR ID'].text.strip()
        st_aadhaar_val = self.fields['ST Aadhaar NO'].text.strip()
        name_val = self.fields['NAME'].text.strip()
        mobile_val = self.fields['MOBILE NUMBER'].text.strip()

        # --- 1. वैलिडेशन चेक ---
        if not sr_no_val:
            self.popup('Validation Error', 'Error: SR NO cannot be blank!'); return
        if pen_val and len(pen_val) != 11:
            self.popup('Validation Error', 'Error: PEN NO must be 11 digits!'); return
        if apaar_val and len(apaar_val) != 12:
            self.popup('Validation Error', 'Error: APAAR ID must be 12 digits!'); return
        if st_aadhaar_val and len(st_aadhaar_val) != 12:
            self.popup('Validation Error', 'Error: ST Aadhaar NO must be 12 digits!'); return
        if not name_val:
            self.popup('Validation Error', 'Error: Student NAME cannot be blank!'); return
        if len(mobile_val) != 10: 
            self.popup('Validation Error', 'Error: MOBILE NUMBER must be 10 digits!'); return
            
        # वर्तमान स्क्रीन की सभी फ़ील्ड्स का साफ़ डेटा निकालना
        current_data = {k: str(v.text.strip()) for k, v in self.fields.items()}
        
        # 👑 [सिंगल फॉर्म डेट क्लीनर, ऑटो-प्रमोशन एवं सेशन हिस्ट्री लॉजिक - UPDATE SAFE]
        MAX_CLASS_LIMIT = 5  # उच्च प्राथमिक (Upper Primary) के लिए इसे 8 कर दें
        CURRENT_SESSION_YEAR = 2026 # वर्तमान सत्र 2026-2027
        
        # 1. दोनों तारीखों को हमेशा शुद्ध DD-MM-YYYY फॉर्मेट में लॉक करना
        clean_adm_date = format_date_dd_mm_yyyy(current_data.get('ADMISSION DATE', ''))
        clean_dob_date = format_date_dd_mm_yyyy(current_data.get('DATE OF BIRTH (DDMMYYYY)', ''))
        
        current_data['ADMISSION DATE'] = clean_adm_date
        current_data['DATE OF BIRTH (DDMMYYYY)'] = clean_dob_date
        
        if clean_dob_date and not current_data.get('DATE OF BIRTH (IN WORDS)', '').strip():
            current_data['DATE OF BIRTH (IN WORDS)'] = date_to_words_eng(clean_dob_date)
        
        # 2. यदि यह छात्र पहले से डेटाबेस में है (UPDATE मोड), तो उसकी असली 'CLASS AT ADMISSION' उठाना
        saved_adm_cls = ""
        if os.path.exists(EXCEL_FILE):
            try:
                chk_df = pd.read_excel(EXCEL_FILE, dtype=str)
                if 'SR NO' in chk_df.columns and 'CLASS AT ADMISSION' in chk_df.columns:
                    target_sr_clean = sr_no_val.replace('.0', '').strip()
                    for _, r_chk in chk_df.iterrows():
                        if str(r_chk.get('SR NO', '')).strip().replace('.0', '') == target_sr_clean:
                            val_adm = str(r_chk.get('CLASS AT ADMISSION', '')).strip()
                            if val_adm and val_adm.lower() != 'nan':
                                saved_adm_cls = val_adm
            except Exception:
                pass
  
        # यदि डेटाबेस में पहले से प्रवेश कक्षा सुरक्षित है तो वही लें, वरना स्क्रीन से लें
        raw_adm_cls = saved_adm_cls if saved_adm_cls else current_data.get('CLASS', 'Class 1')
        m_cls = re.search(r'(\d+)', str(raw_adm_cls))
        clean_adm_cls = f"Class {m_cls.group(1)}" if m_cls else "Class 1"
        current_data['CLASS AT ADMISSION'] = clean_adm_cls
        
        # 3. असली प्रवेश कक्षा और प्रवेश तिथि के आधार पर सही वर्तमान कक्षा निकालना
        curr_cls, sess_history = calculate_promoted_class_history(
            clean_adm_date, clean_adm_cls, max_school_class=MAX_CLASS_LIMIT, target_session_start=CURRENT_SESSION_YEAR
        )

        current_data['CLASS'] = curr_cls
        current_data['STUDENT STATUS'] = 'Active' if 'Passed Out' not in curr_cls else 'Passed Out'
        for s_col, s_val in sess_history.items():
            current_data[s_col] = s_val
            
        base_columns = [
            'SR NO', 'PEN NO', 'APAAR ID', 'NAME', "FATHER'S NAME", "MOTHER'S NAME",
            'DATE OF BIRTH (DDMMYYYY)', 'GENDER', 'CLASS AT ADMISSION', 'CLASS', 'STUDENT STATUS',
            'TC NUMBER', 'TERMINATION DATE', 'TC REASON',
            'ST Aadhaar NO', 'FATHER Aadhaar NO', 'MOTHER Aadhaar NO', "FATHER'S NAME AS PER STUDENT'S Aadhaar",
            'MOBILE NUMBER', 'CATEGORY', 'BANK NAME', 'BANK IFSC CODE', 'A/C NUMBER', 
            'A/C HOLDER NAME', 'A/C HOLDER Aadhaar NUMBER', 'RELATION OF A/C HOLDER WITH STUDENT',
            'ADMISSION DATE', 'CWSN (YES/NO)', 'SAME FAMILY', 'PRESENT TIME AVAILABILITY', 
            'ADDRESS', 'DATE OF BIRTH (IN WORDS)'
        ]
        
        try:
            # --- 📸 फोटो मैनेजर (SameFileError से सुरक्षित) ---
            if hasattr(self, 'selected_photo_path') and self.selected_photo_path and os.path.exists(self.selected_photo_path):
                _, ext = os.path.splitext(self.selected_photo_path)
                dest_photo_path = os.path.abspath(os.path.join(PHOTO_DIR, f"{sr_no_val}{ext}"))
                if os.path.abspath(self.selected_photo_path) != dest_photo_path:
                    shutil.copy2(self.selected_photo_path, dest_photo_path)
                self.selected_photo_path = None

            # --- 🧹 2. डेटाबेस क्लीनर, सेशन मर्जर और री-ऑर्डर इंजन ---
            records_list = []
            all_session_cols = set(sess_history.keys())
            
            if os.path.exists(EXCEL_FILE):
                old_df = pd.read_excel(EXCEL_FILE, dtype=str)
                for c in old_df.columns:
                    if str(c).startswith('SESSION_'):
                        all_session_cols.add(str(c).strip())
                        
                for _, row in old_df.iterrows():
                    row_dict = {}
                    raw_sr = ""
                    for c in old_df.columns:
                        if str(c).strip().upper() == 'SR NO':
                            raw_sr = str(row[c]).strip().replace('.0', '')
                            break
                    
                    if not raw_sr or raw_sr == 'nan' or raw_sr == '' or len(raw_sr) > 8:
                        continue
                        
                    for expected_col in base_columns:
                        val = ""
                        for old_col in old_df.columns:
                            clean_ec = expected_col.lower().replace("'", "").replace("’", "").strip()
                            clean_oc = str(old_col).lower().replace("'", "").replace("’", "").strip()
                            if clean_ec == clean_oc:
                                val = str(row[old_col]).strip().replace('.0', '')
                                if val.lower() == 'nan': val = ""
                                break
                        row_dict[expected_col] = val
                        
                    # पुराने सेशन कॉलम्स का डेटा सुरक्षित रखना
                    for s_c in all_session_cols:
                        if s_c in old_df.columns:
                            s_v = str(row[s_c]).strip()
                            row_dict[s_c] = "" if s_v.lower() == 'nan' else s_v
                        else:
                            row_dict[s_c] = ""
                            
                    if row_dict.get('SR NO'):
                        records_list.append(row_dict)
            
            # --- 🔄 3. डुप्लीकेट डिलीटर और लाइव अपडेट मार्चिंग ---
            new_records = []
            sr_updated = False
            clean_target_sr = str(sr_no_val).replace('.0', '').strip().lower()
            
            for rec in records_list:
                if str(rec['SR NO']).lower() == clean_target_sr:
                    # यदि पहले से TC विवरण दर्ज है और नया स्टेटस Active है, तो TC कॉलम साफ़ रखना या पुराने सुरक्षित रखना
                    for tc_col in ['TC NUMBER', 'TERMINATION DATE', 'TC REASON']:
                        if tc_col not in current_data:
                            current_data[tc_col] = ""
                    new_records.append(current_data)
                    sr_updated = True
                else:
                    new_records.append(rec)
            
            if not sr_updated:
                for tc_col in ['TC NUMBER', 'TERMINATION DATE', 'TC REASON']:
                    if tc_col not in current_data:
                        current_data[tc_col] = ""
                new_records.append(current_data)
                
            final_df = pd.DataFrame(new_records)
            
            if not final_df.empty and 'SR NO' in final_df.columns:
                final_df['SR_CLEAN_KEY'] = final_df['SR NO'].astype(str).str.strip().str.lower()
                final_df.drop_duplicates(subset=['SR_CLEAN_KEY'], keep='last', inplace=True)
                final_df.drop(columns=['SR_CLEAN_KEY'], inplace=True)
            
            ordered_columns = base_columns + sorted(list(all_session_cols))
            for col in ordered_columns:
                if col not in final_df.columns:
                    final_df[col] = ""
            
            final_ordered_df = final_df[ordered_columns].copy()
            final_ordered_df = final_ordered_df.astype(str).replace('nan', '')
            final_ordered_df.to_excel(EXCEL_FILE, index=False)
            
            if hasattr(self, 'current_loaded_index'):
                self.current_loaded_index = None
                
            self.popup('System Message', f"SR NO: {sr_no_val} Saved!\nAdmission Class: {clean_adm_cls} ➔ Current Session Class: {curr_cls}")
            self.reset_all(None)
            
        except Exception as e: 
            self.popup('Error', f"Saving System Failed: {str(e)}")

    def load_dbt_view(self):
        self.content_area.clear_widgets(); self.current_view = 'dbt'; self.dbt_fields = {}; self.dbt_inputs = []
        is_mob = (kivy_platform != 'win')
        with self.content_area.canvas.before:
            Color(0.93, 0.95, 0.94, 1); self.c_bg = Rectangle(size=self.content_area.size, pos=self.content_area.pos)
        self.content_area.bind(size=lambda ins, val: setattr(self.c_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.c_bg, 'pos', ins.pos))
        
        lbl_hdr = Label(text='STUDENT D.B.T. MASTER PORTAL', font_size=sp(17) if is_mob else 19, bold=True, color=(0,0.35,0.25,1), size_hint_y=None, height=dp(36) if is_mob else 38, halign='center', valign='middle')
        lbl_hdr.bind(size=lbl_hdr.setter('text_size'))
        self.content_area.add_widget(lbl_hdr)
        
        # 🎛️ टॉप कंट्रोल पैनल (मोबाइल पर 2 कॉलम ताकि कोई बटन या स्पिनर न कटे)
        top_bar = GridLayout(cols=2 if is_mob else 7, size_hint_y=None, height=dp(200) if is_mob else 50, spacing=dp(8) if is_mob else 10, padding=5)
        top_bar.add_widget(Label(text='Select Class:', color=(0,0,0,1), bold=True, font_size=sp(13) if is_mob else 13))
        self.dbt_class_spinner = CustomSpinner(text='Class 1', values=('Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5'), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.dbt_class_spinner.bind(text=lambda sp, tx: self.refresh_dbt_grid()); top_bar.add_widget(self.dbt_class_spinner)
        
        top_bar.add_widget(Label(text='Select Year:', color=(0,0,0,1), bold=True, font_size=sp(13) if is_mob else 13))
        self.dbt_year_spinner = CustomSpinner(text='2026', values=('2026', '2027', '2028', '2029', '2030'), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.dbt_year_spinner.bind(text=lambda sp, tx: self.refresh_dbt_grid()); top_bar.add_widget(self.dbt_year_spinner)
        
        btn_upload_dbt_excel = Button(text='UPLOAD EXCEL', background_color=(0.1, 0.4, 0.8, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
        btn_upload_dbt_excel.bind(on_press=self.upload_department_dbt_excel)
        top_bar.add_widget(btn_upload_dbt_excel)
        
        btn_print_school_dbt = Button(text='PRINT REPORT', background_color=(0.85, 0.45, 0.0, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
        btn_prerna_sync = Button(text='PRERNA OTP SYNC', background_color=(0.05, 0.55, 0.25, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
        btn_prerna_sync.bind(on_press=self.open_prerna_portal_dbt_sync)
        top_bar.add_widget(btn_prerna_sync)
        btn_print_school_dbt.bind(on_press=lambda x: self.generate_school_consolidated_dbt_pdf())
        top_bar.add_widget(btn_print_school_dbt)
        
        self.content_area.add_widget(top_bar)
        
        self.dbt_grid_box = BoxLayout(orientation='vertical', padding=5); self.content_area.add_widget(self.dbt_grid_box)
        
        al = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 45, spacing=10)
        self.btn_save_dbt = CustomButton(text='SAVE DBT DATA', background_color=(0.02, 0.45, 0.35, 1), bold=True)
        self.btn_save_dbt.bind(on_press=self.save_dbt_data)
        self.btn_back_dbt = CustomButton(text='BACK', background_color=(0.7, 0.1, 0.1, 1), bold=True)
        self.btn_back_dbt.bind(on_press=lambda x: self.show_welcome())
        al.add_widget(self.btn_save_dbt); al.add_widget(self.btn_back_dbt); self.content_area.add_widget(al)
        
        self.dbt_tab_index = 0
        self.refresh_dbt_grid()

    def _is_cell_red_colored(self, cell_obj):
        try:
            def _check_hex_red(rgb_val):
                if not rgb_val:
                    return False
                s = str(rgb_val).strip().upper()
                if len(s) == 8:
                    s = s[2:]
                if len(s) == 6 and all(c in '0123456789ABCDEF' for c in s):
                    r_v = int(s[0:2], 16)
                    g_v = int(s[2:4], 16)
                    b_v = int(s[4:6], 16)
                    if r_v >= 150 and g_v <= 110 and b_v <= 110:
                        return True
                return False

            if cell_obj.fill and cell_obj.fill.fill_type not in [None, 'none']:
                fg = cell_obj.fill.fgColor
                if fg and fg.type == 'rgb' and _check_hex_red(fg.rgb):
                    return True
                st = cell_obj.fill.start_color
                if st and st.type == 'rgb' and _check_hex_red(st.rgb):
                    return True

            if cell_obj.font and cell_obj.font.color and cell_obj.font.color.type == 'rgb':
                if _check_hex_red(cell_obj.font.color.rgb):
                    return True
        except Exception:
            pass
        return False

    # ⚡ [SUPER-FAST RAM CACHE ENGINE + RED CELL INACTIVE DETECTOR]
    def _get_fast_excel_records(self, file_path):
        import os, openpyxl
        if not os.path.exists(file_path):
            return []

        if not hasattr(self, '_excel_ram_cache'):
            self._excel_ram_cache = {}

        current_mtime = os.path.getmtime(file_path)
        cached_entry = self._excel_ram_cache.get(file_path)

        if cached_entry and cached_entry['mtime'] == current_mtime:
            return cached_entry['records']

        records = []
        is_student_db = ('student_database' in os.path.basename(file_path).lower())
        try:
            # Student_Database.xlsx के लिए read_only=False रखें ताकि सेल का लाल रंग (fill/font) पढ़ा जा सके
            wb = openpyxl.load_workbook(file_path, read_only=(not is_student_db), data_only=True)
            ws = wb.active

            if is_student_db:
                all_rows_cells = list(ws.iter_rows())
                if all_rows_cells:
                    clean_headers = [str(c.value).strip() if c.value is not None else f"COL_{i}" for i, c in enumerate(all_rows_cells[0])]
                    sr_col_idx = next((i for i, h in enumerate(clean_headers) if h.upper() == 'SR NO'), 0)

                    for row_cells in all_rows_cells[1:]:
                        if all(c.value is None for c in row_cells):
                            continue
                        row_dict = {}
                        for idx, c_obj in enumerate(row_cells):
                            if idx < len(clean_headers):
                                s_val = "" if c_obj.value is None else str(c_obj.value).strip()
                                if s_val.endswith('.0'):
                                    s_val = s_val[:-2]
                                row_dict[clean_headers[idx]] = s_val

                        is_red = False
                        if sr_col_idx < len(row_cells):
                            is_red = self._is_cell_red_colored(row_cells[sr_col_idx])
                        row_dict['_IS_RED_INACTIVE'] = 'YES' if is_red else 'NO'
                        records.append(row_dict)
            else:
                rows_iter = ws.iter_rows(values_only=True)
                headers = next(rows_iter, None)
                if headers:
                    clean_headers = [str(h).strip() if h is not None else f"COL_{i}" for i, h in enumerate(headers)]
                    for row_vals in rows_iter:
                        row_dict = {}
                        for idx, val in enumerate(row_vals):
                            if idx < len(clean_headers):
                                s_val = "" if val is None else str(val).strip()
                                if s_val.endswith('.0'):
                                    s_val = s_val[:-2]
                                row_dict[clean_headers[idx]] = s_val
                        records.append(row_dict)

            wb.close()
            self._excel_ram_cache[file_path] = {'mtime': current_mtime, 'records': records}
        except Exception as e:
            print("Fast Cache Read Error:", str(e))
        return records

    def _get_tc_issued_sr_set(self):
        tc_srs = set()
        tc_rows = self._get_fast_excel_records('TC_Database.xlsx')
        for r_t in tc_rows:
            s_val = str(r_t.get('ADMISSION NUMBER (SR NO)', '')).strip().split('.')[0].strip()
            if s_val and s_val.lower() not in ['nan', 'none']:
                tc_srs.add(s_val.lstrip('0') or '0')
        return tc_srs

    #💾 [ONE-CLICK BACKUP ENGINE]: सभी Excel और Photo Folders को Download/Primary_School_Panauta में सेव करना
    def action_backup_all_data(self, instance=None):
        self.sync_all_to_public_download_folder(silent=False)

    def sync_all_to_public_download_folder(self, silent=False):
        import os, shutil
        if kivy_platform != 'android':
            target_root = os.path.join(os.path.expanduser('~'), 'Downloads', 'Primary_School_Panauta')
        else:
            target_root = '/storage/emulated/0/Download/Primary_School_Panauta'

        try:
            if kivy_platform == 'android':
                try:
                    from jnius import autoclass
                    Environment = autoclass('android.os.Environment')
                    if not Environment.isExternalStorageManager():
                        PythonActivity = autoclass('org.kivy.android.PythonActivity')
                        Intent = autoclass('android.content.Intent')
                        Settings = autoclass('android.provider.Settings')
                        Uri = autoclass('android.net.Uri')
                        intent = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION)
                        intent.setData(Uri.parse(f"package:{PythonActivity.mActivity.getPackageName()}"))
                        PythonActivity.mActivity.startActivity(intent)
                        if not silent:
                            self.popup('Permission Required', 'Kripya khulne wali screen par "Allow access to manage all files" ON karein aur dubara Backup dabayein.')
                        return
                except Exception:
                    pass

            os.makedirs(target_root, exist_ok=True)
            copied_count = 0

            # 1. सभी Excel (.xlsx) डेटाबेस फ़ाइलें कॉपी करें
            for fname in os.listdir(os.getcwd()):
                if fname.lower().endswith('.xlsx'):
                    src_f = os.path.join(os.getcwd(), fname)
                    dst_f = os.path.join(target_root, fname)
                    shutil.copy2(src_f, dst_f)
                    copied_count += 1

            # 2. सभी फ़ोटो फ़ोल्डर्स (Small & Capital दोनों नामों से) पब्लिक फ़ोल्डर में बनाएं और कॉपी करें
            folder_mappings = {
                'student_photos': ['student_photos', 'Photos', 'Student_Photos'],
                'staff_photos': ['staff_photos', 'Staff_Photos'],
                'SMC_Photos': ['SMC_Photos', 'smc_photos'],
                'Cook_Photos': ['Cook_Photos', 'cook_photos'],
                'User_Photos': ['User_Photos', 'user_photos'],
                'School_Photo_Gallery': ['School_Photo_Gallery', 'school_photo_gallery'],
                'Bulletin_Uploads': ['Bulletin_Uploads', 'bulletin_uploads']
            }
            for public_folder_name, possible_local_names in folder_mappings.items():
                dst_dir = os.path.join(target_root, public_folder_name)
                os.makedirs(dst_dir, exist_ok=True)

                for local_name in possible_local_names:
                    src_dir = os.path.join(os.getcwd(), local_name)
                    if os.path.exists(src_dir) and os.path.isdir(src_dir):
                        for img_file in os.listdir(src_dir):
                            s_img = os.path.join(src_dir, img_file)
                            if os.path.isfile(s_img):
                                shutil.copy2(s_img, os.path.join(dst_dir, img_file))
                                copied_count += 1

            # 3. Android File Manager को तुरंत रिफ्रेश करें
            if kivy_platform == 'android':
                try:
                    from jnius import autoclass
                    MediaScannerConnection = autoclass('android.media.MediaScannerConnection')
                    PythonActivity = autoclass('org.kivy.android.PythonActivity')
                    MediaScannerConnection.scanFile(PythonActivity.mActivity, [target_root], None, None)
                except Exception:
                    pass

            if not silent:
                self.popup('Folder Sync Complete', f"✅ {copied_count} Files & Photos Saved!\n\nAll Folders Ready in:\nDownload > Primary_School_Panauta")
        except Exception as e:
            if not silent:
                self.popup('Folder Error', f"File Manager me save nahi ho paya:\n{str(e)}")

    # 🔄 [ONE-CLICK RESTORE ENGINE]: Download/Primary_School_Panauta से सारा डेटा और फ़ोटो वापस ऐप में लाना
    def action_restore_all_data(self, instance=None):
        import os, shutil
        if kivy_platform != 'android':
            backup_dir = os.path.join(os.path.expanduser('~'), 'Downloads', 'Primary_School_Panauta')
        else:
            backup_dir = '/storage/emulated/0/Download/Primary_School_Panauta'

        if not os.path.exists(backup_dir):
            self.popup('Restore Alert', 'Download folder me "Primary_School_Panauta" nahi mila!')
            return

        try:
            restored_count = 0
            # 1. सभी Excel फ़ाइलें वापस ऐप में लाएं
            for fname in os.listdir(backup_dir):
                if fname.lower().endswith('.xlsx'):
                    shutil.copy2(os.path.join(backup_dir, fname), os.path.join(os.getcwd(), fname))
                    restored_count += 1

            # 2. सभी फ़ोटो फ़ोल्डर्स वापस ऐप में लाएं
            photo_folders = ['student_photos', 'staff_photos', 'SMC_Photos', 'Cook_Photos', 'User_Photos', 'School_Photo_Gallery', 'Bulletin_Uploads']
            for folder_name in photo_folders:
                src_p_dir = os.path.join(backup_dir, folder_name)
                if os.path.exists(src_p_dir) and os.path.isdir(src_p_dir):
                    dst_p_dir = os.path.join(os.getcwd(), folder_name)
                    os.makedirs(dst_p_dir, exist_ok=True)
                    for img_file in os.listdir(src_p_dir):
                        s_img = os.path.join(src_p_dir, img_file)
                        if os.path.isfile(s_img):
                            shutil.copy2(s_img, os.path.join(dst_p_dir, img_file))
                            restored_count += 1

            # RAM कैश साफ़ करें ताकि नया डेटा तुरंत दिखे
            if hasattr(self, '_excel_ram_cache'):
                self._excel_ram_cache = {}

            self.popup('Restore Successful', f"✅ {restored_count} Files & Photos Restored!\nApp me purana data wapas aa gaya hai.")
        except Exception as e:
            self.popup('Restore Error', f"Restore fail ho gaya:\n{str(e)}")

    def _is_student_active_in_session(self, row, target_year_str, tc_sr_set):
        if str(row.get('_IS_RED_INACTIVE', '')).strip().upper() == 'YES':
            return False

        raw_sr = str(row.get('SR NO', '')).strip().split('.')[0].strip()
        norm_sr = (raw_sr.lstrip('0') or '0') if raw_sr.isdigit() else raw_sr.upper()
        if norm_sr and norm_sr in tc_sr_set:
            return False

        st_status1 = str(row.get('STUDENT STATUS', '')).strip().upper()
        st_status2 = str(row.get('STATUS', '')).strip().upper()
        cls_val = str(row.get('CLASS', '')).strip().upper()
        combined = f"{st_status1} {st_status2} {cls_val}"
        if any(k in combined for k in ['INACTIVE', 'LEFT', 'TC', 'PASSOUT', 'PASSED OUT', 'DELETED']):
            return False

        rec_sess = str(row.get('SESSION', row.get('ACADEMIC YEAR', row.get('YEAR', '')))).strip()
        if rec_sess and rec_sess.lower() not in ['nan', 'none', '']:
            yr_clean = str(target_year_str).strip()
            if yr_clean and yr_clean not in rec_sess:
                return False

        return True

    def open_class_promotion_popup(self, instance=None):
        is_mob = (kivy_platform != 'win')
        pl = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 18, spacing=dp(12))

        info_lbl = Label(
            text="SESSION CLASS PROMOTION WIZARD:\n\n• Class 1 -> Class 2\n• Class 2 -> Class 3\n• Class 3 -> Class 4\n• Class 4 -> Class 5\n• Class 5 -> PASSED OUT (Inactive)\n\n(TC Issued students will remain unchanged)",
            color=(1, 1, 1, 1),
            font_size=sp(13) if is_mob else 13.5,
            halign='left',
            valign='middle',
            size_hint_y=None,
            height=dp(165) if is_mob else 155
        )
        info_lbl.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(8), None)))
        pl.add_widget(info_lbl)

        yr_row = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(42) if is_mob else 38)
        yr_row.add_widget(Label(text='New Academic Year:', color=(1, 1, 0.7, 1), bold=True, font_size=sp(13.5) if is_mob else 13))
        sp_new_yr = CustomSpinner(text='2027', values=('2026', '2027', '2028', '2029', '2030'), size_hint_y=None, height=dp(42) if is_mob else 36)
        yr_row.add_widget(sp_new_yr)
        pl.add_widget(yr_row)

        btn_row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44) if is_mob else 40)
        btn_promote = Button(text='PROMOTE ALL STUDENTS', background_color=(0.05, 0.55, 0.25, 1), bold=True, font_size=sp(12.5) if is_mob else 13)
        btn_cancel = Button(text='CANCEL', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(13) if is_mob else 13)
        btn_row.add_widget(btn_promote); btn_row.add_widget(btn_cancel)
        pl.add_widget(btn_row)

        pop_promo = Popup(
            title='Annual Class Promotion Engine',
            content=pl,
            size_hint=(0.94, 0.65) if is_mob else (0.50, 0.56),
            auto_dismiss=False,
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_cancel.bind(on_press=pop_promo.dismiss)

        def _execute_promotion(x):
            if not os.path.exists(EXCEL_FILE):
                self.popup('Alert', 'Student Database not found!')
                return
            new_yr = sp_new_yr.text.strip()
            try:
                df = pd.read_excel(EXCEL_FILE, dtype=str)
                tc_srs = self._get_tc_issued_sr_set()
                all_cols = list(df.columns)
                if 'STATUS' not in all_cols:
                    all_cols.append('STATUS')
                if 'SESSION' not in all_cols:
                    all_cols.append('SESSION')

                promo_map = {
                    '1': 'Class 2', 'class 1': 'Class 2', 'class-1': 'Class 2',
                    '2': 'Class 3', 'class 2': 'Class 3', 'class-2': 'Class 3',
                    '3': 'Class 4', 'class 3': 'Class 4', 'class-3': 'Class 4',
                    '4': 'Class 5', 'class 4': 'Class 5', 'class-4': 'Class 5',
                }

                updated_rows = []
                promoted_cnt = 0
                passout_cnt = 0

                for _, r in df.iterrows():
                    rd = {c: ('' if str(r.get(c, '')).strip().lower() in ['nan', 'none'] else str(r.get(c, '')).strip()) for c in all_cols}
                    raw_sr = rd.get('SR NO', '').split('.')[0].strip()
                    norm_sr = (raw_sr.lstrip('0') or '0') if raw_sr.isdigit() else raw_sr.upper()
                    curr_status = rd.get('STATUS', '').upper()

                    if norm_sr in tc_srs or curr_status in ['TC', 'LEFT', 'INACTIVE', 'PASSED OUT', 'PASSOUT']:
                        if norm_sr in tc_srs and not curr_status:
                            rd['STATUS'] = 'TC'
                        updated_rows.append(rd)
                        continue

                    c_low = rd.get('CLASS', '').strip().lower()
                    if c_low in promo_map:
                        rd['CLASS'] = promo_map[c_low]
                        rd['STATUS'] = 'ACTIVE'
                        rd['SESSION'] = new_yr
                        promoted_cnt += 1
                    elif c_low in ['5', 'class 5', 'class-5']:
                        rd['STATUS'] = 'PASSED OUT'
                        passout_cnt += 1

                    updated_rows.append(rd)

                pd.DataFrame(updated_rows, columns=all_cols).to_excel(EXCEL_FILE, index=False)
                pop_promo.dismiss()
                self.popup(
                    'Promotion Completed',
                    f"Session {new_yr} Promotion Done!\n\nPromoted (Class 1-4): {promoted_cnt} Students\nClass 5 Passed Out: {passout_cnt} Students"
                )
            except Exception as ex:
                self.popup('Promotion Error', str(ex))

        btn_promote.bind(on_press=_execute_promotion)
        pop_promo.open()

    def refresh_dbt_grid(self):
        self.dbt_grid_box.clear_widgets()
        self.dbt_fields = {}
        dynamic_inputs = []
        is_mob = (kivy_platform != 'win')
        
        import os
        from kivy.graphics import Color, Rectangle
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.label import Label
        from kivy.uix.button import Button
        
        sel_class = self.dbt_class_spinner.text.strip().lower()
        sel_year = self.dbt_year_spinner.text.strip()
        dbt_file = 'DBT_Database.xlsx'
        
        scroll = ScrollView(do_scroll_x=True, do_scroll_y=True)
        grid_table = GridLayout(cols=7, spacing=(1, 1), size_hint_x=None if is_mob else 1, size_hint_y=None, padding=(2, 2, 2, 10))
        grid_table.bind(minimum_height=grid_table.setter('height'))
        
        col_w = [dp(60), dp(150), dp(150), dp(85), dp(130), dp(140), dp(145)] if is_mob else [55, 130, 135, 75, 120, 120, 125]
        if is_mob:
            grid_table.width = sum(col_w)
        grid_table.cols_minimum = {i: col_w[i] for i in range(7)}
        
        with grid_table.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            self.gt_dbt_bg = Rectangle(size=grid_table.size, pos=grid_table.pos)
        grid_table.bind(size=lambda ins, val: setattr(self.gt_dbt_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.gt_dbt_bg, 'pos', ins.pos))
        
        def make_dbt_hdr_cell(txt, idx):
            lbl = Label(text=txt, color=(1,1,1,1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_x=None if is_mob else 1, width=col_w[idx], size_hint_y=None, height=dp(42) if is_mob else 38, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(0, 0.35, 0.25, 1)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl

        headers_dbt = ['SR NO', 'STUDENT NAME', "FATHER'S NAME", 'CLASS', 'PAYMENT STATUS', 'A/C NUMBER', 'BANK NAME']
        for i, h in enumerate(headers_dbt): 
            grid_table.add_widget(make_dbt_hdr_cell(h, i))
            
        def make_dbt_data_cell(txt, bg_col, idx, is_status=False):
            t_col = (0,0,0,1)
            is_bold = False
            if is_status:
                is_bold = True
                if 'SUCCESS' in str(txt).upper(): t_col = (0.02, 0.45, 0.1, 1)
                else: t_col = (0.75, 0.1, 0.1, 1)
            lbl = Label(text=str(txt), color=t_col, bold=is_bold, font_size=sp(12) if is_mob else 11, size_hint_x=None if is_mob else 1, width=col_w[idx], size_hint_y=None, height=dp(38) if is_mob else 34, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(*bg_col)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl

        saved_dbt_records = {}
        if os.path.exists(dbt_file):
            try:
                df_old = pd.read_excel(dbt_file, dtype=str)
                for col in df_old.columns: df_old[col] = df_old[col].astype(str).str.strip()
                for _, r in df_old.iterrows():
                    s_id = str(r.get('SR NO', '')).strip()
                    r_class = str(r.get('Class', '')).lower()
                    r_year = str(r.get('Year', ''))
                    if r_class == sel_class and r_year == sel_year:
                        saved_dbt_records[s_id] = {
                            'status': str(r.get('Payment Status', 'Pending')),
                            'acc': str(r.get('Account No', '---')),
                            'bank': str(r.get('Bank Name', '---')),
                            'tx': str(r.get('Transaction ID', '---'))
                        }
            except: pass
            
        if os.path.exists(EXCEL_FILE):
            try:
                all_students = self._get_fast_excel_records(EXCEL_FILE)
                tc_srs = self._get_tc_issued_sr_set()
                class_num = sel_class.replace('class', '').strip()
                r_idx = 0
                for idx, row in enumerate(all_students):
                    r_cls_raw = str(row.get('CLASS', '')).strip().lower()
                    r_cls_num = r_cls_raw.replace('class', '').strip()
                    if r_cls_raw != sel_class and r_cls_num != class_num:
                        continue
                    if not self._is_student_active_in_session(row, sel_year, tc_srs):
                        continue

                    raw_sr = str(row.get('SR NO', '')).strip()
                    sr_val = raw_sr.split('.')[0].strip() if '.' in raw_sr else raw_sr
                    if not sr_val or sr_val.lower() in ['nan', 'none']:
                        sr_val = str(idx + 1)
                    
                    name_val = str(row.get('NAME', '')).strip().upper()
                    father_val = str(row.get("FATHER'S NAME", '')).strip().upper()
                    class_val = str(row.get('CLASS', '')).strip()

                    record = saved_dbt_records.get(sr_val, {'status': 'Pending', 'acc': '---', 'bank': '---', 'tx': '---'})
                    c_bg = (0.98, 0.98, 0.98, 1) if r_idx % 2 == 0 else (0.92, 0.94, 0.96, 1)
                    
                    grid_table.add_widget(make_dbt_data_cell(sr_val, c_bg, 0))
                    grid_table.add_widget(make_dbt_data_cell(name_val, c_bg, 1))
                    grid_table.add_widget(make_dbt_data_cell(father_val, c_bg, 2))
                    grid_table.add_widget(make_dbt_data_cell(class_val, c_bg, 3))
                    grid_table.add_widget(make_dbt_data_cell(record['status'], c_bg, 4, is_status=True))
                    grid_table.add_widget(make_dbt_data_cell(record['acc'], c_bg, 5))
                    grid_table.add_widget(make_dbt_data_cell(record['bank'], c_bg, 6))
                    
                    self.dbt_fields[sr_val] = {
                        'name': name_val, 'father': father_val, 'class': class_val,
                        'status': record['status'], 'acc': record['acc'], 'bank': record['bank'], 'tx': record['tx']
                    }
                    r_idx += 1
            except Exception as e:
                print("DBT UI Loader Error:", str(e))

        scroll.add_widget(grid_table); self.dbt_grid_box.add_widget(scroll)
        self.dbt_master_tabs = [self.dbt_class_spinner, self.dbt_year_spinner, self.btn_save_dbt, self.btn_back_dbt]

    def upload_department_dbt_excel(self, instance):
        def process_dbt_excel_file(file_path):
            if not file_path:
                return
            try:
                if file_path.lower().endswith('.csv'):
                    dept_df = pd.read_csv(file_path, dtype=str)
                else:
                    dept_df = pd.read_excel(file_path, dtype=str)
                    
                dept_df.columns = [str(c).strip() for c in dept_df.columns]
                
                # पहली 5 पंक्तियों में असली हेडर पंक्ति खोजें
                for skip_r in range(1, 5):
                    if any(k in c.lower() for c in dept_df.columns for k in ['student sr', 'sr no', 'sr. no', 'admission']):
                        break
                    if file_path.lower().endswith('.csv'):
                        dept_df = pd.read_csv(file_path, dtype=str, skiprows=skip_r)
                    else:
                        dept_df = pd.read_excel(file_path, dtype=str, skiprows=skip_r)
                    dept_df.columns = [str(c).strip() for c in dept_df.columns]
                
                sr_col = next((c for c in dept_df.columns if any(k in c.lower() for k in ['student sr', 'sr no', 'sr. no', 'admission'])), None)
                if not sr_col:
                    self.popup('Process Error', "Excel file me 'Student SR No.' ya 'SR NO' column nahi mila!")
                    return
                    
                status_col = next((c for c in dept_df.columns if 'payment status' in c.lower() or 'status' in c.lower()), 'Payment Status')
                acc_col = next((c for c in dept_df.columns if 'account no' in c.lower() or 'a/c' in c.lower()), 'Payment Account No')
                tx_col = next((c for c in dept_df.columns if 'transaction id' in c.lower()), 'Transaction ID')
                bank_col = next((c for c in dept_df.columns if 'bank name' in c.lower()), 'Payment Bank Name')
                
                def _norm_sr(val):
                    raw = str(val).strip()
                    s = raw.split('.')[0].strip() if '.' in raw else raw
                    return (s.lstrip('0') or '0') if s.isdigit() else s.upper()

                dept_lookup = {}
                for _, d_row in dept_df.iterrows():
                    raw_d_sr = str(d_row.get(sr_col, '')).strip()
                    if not raw_d_sr or raw_d_sr.lower() in ['nan', 'none']:
                        continue
                    clean_d_sr = _norm_sr(raw_d_sr)
                    if clean_d_sr:
                        dept_lookup[clean_d_sr] = d_row
                
                match_counter = 0
                for sr_id in list(self.dbt_fields.keys()):
                    clean_screen_sr = _norm_sr(sr_id)
                    if clean_screen_sr in dept_lookup:
                        match_counter += 1
                        target_row = dept_lookup[clean_screen_sr]

                        raw_acc = str(target_row.get(acc_col, '---')).strip()
                        if 'e+' in raw_acc.lower():
                            try:
                                from decimal import Decimal
                                raw_acc = f"{Decimal(raw_acc):.0f}"
                            except Exception:
                                try:
                                    raw_acc = f"{float(raw_acc):.0f}"
                                except Exception:
                                    pass
                                
                        p_status = str(target_row.get(status_col, 'Pending')).strip()
                        p_tx = str(target_row.get(tx_col, '---')).strip()
                        p_bank = str(target_row.get(bank_col, '---')).strip()
                        
                        self.dbt_fields[sr_id]['status'] = p_status if p_status and p_status != '-' else 'Pending'
                        self.dbt_fields[sr_id]['acc'] = raw_acc if raw_acc and raw_acc not in ['nan', '-'] else '---'
                        self.dbt_fields[sr_id]['tx'] = p_tx if p_tx and p_tx not in ['nan', '-'] else '---'
                        self.dbt_fields[sr_id]['bank'] = p_bank if p_bank and p_bank not in ['nan', '-'] else '---'
                
                if match_counter > 0:
                    self.rebuild_dbt_ui_from_memory()
                    self.popup('Upload Hub', f"Success! {match_counter} Students records and Bank details updated from Excel.")
                else:
                    self.popup('Alert', "SR NO Mismatch! Selected Class ke bachhon ka SR No. Excel file se match nahi hua.")
            except Exception as ex:
                self.popup('Process Error', f"Excel Parsing Failed: {str(ex)}")

        select_file_cross_platform(
            "Select Department DBT Excel File",
            [("Excel/CSV Files", "*.xlsx *.xls *.csv")],
            process_dbt_excel_file
        )

    def rebuild_dbt_ui_from_memory(self):
        if not hasattr(self, 'dbt_grid_box'): return
        self.dbt_grid_box.clear_widgets()
        is_mob = (kivy_platform != 'win')
        from kivy.graphics import Color, Rectangle
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.gridlayout import GridLayout
        
        scroll = ScrollView(do_scroll_x=True, do_scroll_y=True)
        grid_table = GridLayout(cols=7, spacing=(1, 1), size_hint_x=None if is_mob else 1, size_hint_y=None, padding=(2, 2, 2, 10))
        grid_table.bind(minimum_height=grid_table.setter('height'))
        
        col_w = [dp(60), dp(150), dp(150), dp(85), dp(130), dp(140), dp(145)] if is_mob else [55, 130, 135, 75, 120, 120, 125]
        grid_table.width = sum(col_w)
        grid_table.cols_minimum = {i: col_w[i] for i in range(7)}
        
        with grid_table.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            self.gt_dbt_bg2 = Rectangle(size=grid_table.size, pos=grid_table.pos)
        grid_table.bind(size=lambda ins, val: setattr(self.gt_dbt_bg2, 'size', ins.size), pos=lambda ins, val: setattr(self.gt_dbt_bg2, 'pos', ins.pos))
        
        def make_dbt_hdr_cell(txt, idx):
            lbl = Label(text=txt, color=(1,1,1,1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_x=None if is_mob else 1, width=col_w[idx], size_hint_y=None, height=dp(42) if is_mob else 38, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(0, 0.35, 0.25, 1)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl

        headers = ['SR NO', 'STUDENT NAME', "FATHER'S NAME", 'CLASS', 'PAYMENT STATUS', 'A/C NUMBER', 'BANK NAME']
        for i, h in enumerate(headers): grid_table.add_widget(make_dbt_hdr_cell(h, i))
        
        def make_dbt_data_cell(txt, bg_col, idx, is_status=False):
            t_col = (0,0,0,1)
            is_bold = False
            if is_status:
                is_bold = True
                if 'SUCCESS' in str(txt).upper(): t_col = (0.02, 0.45, 0.1, 1)
                else: t_col = (0.75, 0.1, 0.1, 1)
            lbl = Label(text=str(txt), color=t_col, bold=is_bold, font_size=sp(12) if is_mob else 11, size_hint_x=None if is_mob else 1, width=col_w[idx], size_hint_y=None, height=dp(38) if is_mob else 34, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(*bg_col)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl
        
        for r_idx, (sr_id, record) in enumerate(self.dbt_fields.items()):
            c_bg = (0.98, 0.98, 0.98, 1) if r_idx % 2 == 0 else (0.92, 0.94, 0.96, 1)
            grid_table.add_widget(make_dbt_data_cell(str(sr_id), c_bg, 0))
            grid_table.add_widget(make_dbt_data_cell(record['name'], c_bg, 1))
            grid_table.add_widget(make_dbt_data_cell(record['father'], c_bg, 2))
            grid_table.add_widget(make_dbt_data_cell(record['class'], c_bg, 3))
            grid_table.add_widget(make_dbt_data_cell(record['status'], c_bg, 4, is_status=True))
            grid_table.add_widget(make_dbt_data_cell(record['acc'], c_bg, 5))
            grid_table.add_widget(make_dbt_data_cell(record['bank'], c_bg, 6))
            
        scroll.add_widget(grid_table); self.dbt_grid_box.add_widget(scroll)
    
    def save_dbt_data(self, instance):
        if not self.dbt_fields: return
        cls = self.dbt_class_spinner.text.strip(); yr = self.dbt_year_spinner.text.strip(); dbt_list = []
        dbt_file = 'DBT_Database.xlsx'
        
        for sr, record in self.dbt_fields.items():
            dbt_list.append({
                'Class': cls, 'Year': yr, 'SR NO': str(sr).strip(), 
                'NAME': record['name'], "FATHER'S NAME": record['father'],
                'Payment Status': record['status'], 'Account No': record['acc'], 'Bank Name': record['bank'], 'Transaction ID': record['tx']
            })
        try:
            new_df = pd.DataFrame(dbt_list)
            if not os.path.exists(dbt_file): 
                new_df.to_excel(dbt_file, index=False)
            else:
                old_df = pd.read_excel(dbt_file, dtype=str)
                kept_rows = []
                for _, r_old in old_df.iterrows():
                    r_c = str(r_old.get('Class', '')).strip().lower()
                    r_y = str(r_old.get('Year', '')).strip()
                    if not (r_c == cls.lower() and r_y == yr):
                        kept_rows.append(dict(r_old))
                cleaned_old_df = pd.DataFrame(kept_rows, columns=old_df.columns)
                pd.concat([cleaned_old_df, new_df], ignore_index=True).to_excel(dbt_file, index=False)
                
            self.popup('Success', f"{cls} सत्र {yr} का DBT रिकॉर्ड बैंक विवरण के साथ सुरक्षित!")
            self.refresh_dbt_grid()
        except Exception as e: self.popup('Error', str(e))
            
    def open_prerna_portal_dbt_sync(self, instance):
        is_mob = (kivy_platform != 'win')
        pl = BoxLayout(orientation='vertical', padding=dp(14) if is_mob else 18, spacing=dp(10))

        info_lbl = Label(
            text="1. Click 'OPEN PRERNA PORTAL' below.\n2. Enter Mobile No. & Verify OTP on Prerna.\n3. Open 'DBT Report / Student Payment Status' & click Export Excel.\n4. Click 'AUTO-LOAD DOWNLOADED DBT DATA' below.",
            color=(1, 1, 1, 1),
            font_size=sp(13) if is_mob else 13,
            halign='left',
            valign='middle',
            size_hint_y=None,
            height=dp(115) if is_mob else 100
        )
        info_lbl.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(8), None)))
        pl.add_widget(info_lbl)

        btn_open_web = Button(
            text='1. OPEN PRERNA PORTAL (OTP LOGIN)',
            background_color=(0.08, 0.42, 0.78, 1),
            bold=True,
            font_size=sp(13) if is_mob else 13,
            size_hint_y=None,
            height=dp(44) if is_mob else 40
        )

        btn_auto_fetch = Button(
            text='2. AUTO-LOAD DOWNLOADED DBT DATA',
            background_color=(0.05, 0.58, 0.25, 1),
            bold=True,
            font_size=sp(13) if is_mob else 13,
            size_hint_y=None,
            height=dp(44) if is_mob else 40
        )

        btn_close_p = Button(
            text='CLOSE',
            background_color=(0.75, 0.15, 0.15, 1),
            bold=True,
            font_size=sp(13) if is_mob else 13,
            size_hint_y=None,
            height=dp(42) if is_mob else 38
        )

        pl.add_widget(btn_open_web)
        pl.add_widget(btn_auto_fetch)
        pl.add_widget(btn_close_p)

        pop_prerna = Popup(
            title='Prerna Portal Live DBT Sync',
            content=pl,
            size_hint=(0.94, 0.62) if is_mob else (0.50, 0.52),
            auto_dismiss=False,
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_close_p.bind(on_press=pop_prerna.dismiss)

        def _launch_prerna_browser(x):
            prerna_url = "https://prernaup.in"
            try:
                if kivy_platform == 'android':
                    from jnius import autoclass
                    PythonActivity = autoclass('org.kivy.android.PythonActivity')
                    Intent = autoclass('android.content.Intent')
                    Uri = autoclass('android.net.Uri')
                    intent = Intent(Intent.ACTION_VIEW, Uri.parse(prerna_url))
                    PythonActivity.mActivity.startActivity(intent)
                else:
                    import webbrowser
                    webbrowser.open(prerna_url)
            except Exception as e:
                self.popup('Browser Alert', f'Please open https://prernaup.in in browser.\n({str(e)})')

        def _auto_scan_and_load_dbt(x):
            search_dirs = ['/storage/emulated/0/Download', '/storage/emulated/0/Downloads'] if kivy_platform == 'android' else [os.path.join(os.path.expanduser('~'), 'Downloads')]
            latest_file = None
            latest_mtime = 0

            for d_path in search_dirs:
                if os.path.exists(d_path):
                    try:
                        for fname in os.listdir(d_path):
                            low_f = fname.lower()
                            if low_f.endswith(('.xlsx', '.xls', '.csv')) and any(k in low_f for k in ['dbt', 'student', 'payment', 'prerna', 'beneficiary', 'pfms']):
                                full_p = os.path.join(d_path, fname)
                                mt = os.path.getmtime(full_p)
                                if mt > latest_mtime:
                                    latest_mtime = mt
                                    latest_file = full_p
                    except Exception:
                        pass

            if latest_file and os.path.exists(latest_file):
                pop_prerna.dismiss()
                self._import_dbt_file_direct(latest_file)
            else:
                pop_prerna.dismiss()
                self.popup('Auto-Scan Info', 'No recent DBT file found in Downloads.\nPlease select the downloaded file manually.')
                self.upload_department_dbt_excel(None)

        btn_open_web.bind(on_press=_launch_prerna_browser)
        btn_auto_fetch.bind(on_press=_auto_scan_and_load_dbt)
        pop_prerna.open()

    def _import_dbt_file_direct(self, file_path):
        try:
            dept_df = pd.read_csv(file_path, dtype=str) if file_path.lower().endswith('.csv') else pd.read_excel(file_path, dtype=str)
            dept_df.columns = [str(c).strip() for c in dept_df.columns]

            # पहली 5 पंक्तियों में असली हेडर पंक्ति खोजें
            for skip_r in range(1, 5):
                if any(k in c.lower() for c in dept_df.columns for k in ['student sr', 'sr no', 'sr. no', 'admission']):
                    break
                dept_df = pd.read_csv(file_path, dtype=str, skiprows=skip_r) if file_path.lower().endswith('.csv') else pd.read_excel(file_path, dtype=str, skiprows=skip_r)
                dept_df.columns = [str(c).strip() for c in dept_df.columns]

            sr_col = next((c for c in dept_df.columns if any(k in c.lower() for k in ['student sr', 'sr no', 'sr. no', 'admission'])), None)
            if not sr_col:
                self.popup('Format Alert', "Prerna Excel me 'Student SR No.' ya 'SR NO' column nahi mila!")
                return

            status_col = next((c for c in dept_df.columns if 'payment status' in c.lower() or 'status' in c.lower()), 'Payment Status')
            acc_col = next((c for c in dept_df.columns if 'account no' in c.lower() or 'a/c' in c.lower()), 'Payment Account No')
            tx_col = next((c for c in dept_df.columns if 'transaction id' in c.lower()), 'Transaction ID')
            bank_col = next((c for c in dept_df.columns if 'bank name' in c.lower()), 'Payment Bank Name')

            def _norm_sr(val):
                raw = str(val).strip()
                s = raw.split('.')[0].strip() if '.' in raw else raw
                return (s.lstrip('0') or '0') if s.isdigit() else s.upper()

            dept_lookup = {}
            for _, d_row in dept_df.iterrows():
                raw_d_sr = str(d_row.get(sr_col, '')).strip()
                if not raw_d_sr or raw_d_sr.lower() in ['nan', 'none']:
                    continue
                clean_d_sr = _norm_sr(raw_d_sr)
                if clean_d_sr:
                    dept_lookup[clean_d_sr] = d_row

            match_counter = 0
            for sr_id in list(self.dbt_fields.keys()):
                clean_screen_sr = _norm_sr(sr_id)
                if clean_screen_sr in dept_lookup:
                    match_counter += 1
                    target_row = dept_lookup[clean_screen_sr]
                    raw_acc = str(target_row.get(acc_col, '---')).strip()
                    if 'e+' in raw_acc.lower():
                        try:
                            from decimal import Decimal
                            raw_acc = f"{Decimal(raw_acc):.0f}"
                        except Exception:
                            try:
                                raw_acc = f"{float(raw_acc):.0f}"
                            except Exception:
                                pass
                    p_status = str(target_row.get(status_col, 'Pending')).strip()
                    p_tx = str(target_row.get(tx_col, '---')).strip()
                    p_bank = str(target_row.get(bank_col, '---')).strip()

                    self.dbt_fields[sr_id]['status'] = p_status if p_status and p_status != '-' else 'Pending'
                    self.dbt_fields[sr_id]['acc'] = raw_acc if raw_acc and raw_acc not in ['nan', '-'] else '---'
                    self.dbt_fields[sr_id]['tx'] = p_tx if p_tx and p_tx not in ['nan', '-'] else '---'
                    self.dbt_fields[sr_id]['bank'] = p_bank if p_bank and p_bank not in ['nan', '-'] else '---'

            if match_counter > 0:
                self.rebuild_dbt_ui_from_memory()
                self.popup('Prerna Sync Success', f"Prerna Portal se {match_counter} bachhon ka DBT data auto-load ho gaya!\nAb 'SAVE DBT DATA' dabakar lock karein.")
            else:
                self.popup('SR Mismatch', 'Selected Class ke bachhon ka SR No. Prerna file se match nahi hua.')
        except Exception as ex:
            self.popup('Prerna Sync Error', str(ex))

    def generate_school_consolidated_dbt_pdf(self):
        import os, re
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors
        
        sel_year = self.dbt_year_spinner.text.strip()
        dbt_file = 'DBT_Database.xlsx'
        if not os.path.exists(dbt_file):
            self.popup('Database Alert', 'DBT Database is empty!'); return
            
        try:
            main_df = pd.read_excel(dbt_file, dtype=str)
            session_rows = []
            for _, r in main_df.iterrows():
                if str(r.get('Year', '')).strip() == sel_year:
                    session_rows.append(dict(r))

            if not session_rows:
                self.popup('No Data', f'No records found for year {sel_year}'); return
                
            total_students = len(session_rows)
            received_count = sum(1 for r in session_rows if any(k in str(r.get('Payment Status', '')).lower() for k in ['receive', 'success']))
            pending_count = total_students - received_count
            
            out_pdf_name = f"School_Consolidated_DBT_Report_{sel_year}.pdf"
            doc_pdf = SimpleDocTemplate(out_pdf_name, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=15)
            pdf_story = []
            
            TEAL_THEME = colors.HexColor("#005A43"); LIGHT_TEAL = colors.HexColor("#E0F2F1")
            h_style_main = ParagraphStyle('H_M_D', fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=TEAL_THEME, alignment=1)
            h_style_sub = ParagraphStyle('H_S_D', fontName='Helvetica-Bold', fontSize=10.5, leading=14, textColor=colors.black, alignment=1)
            th_style = ParagraphStyle('T_H_D', fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=colors.white, alignment=1)
            td_bold = ParagraphStyle('T_D_B_D', fontName='Helvetica-Bold', fontSize=8, leading=10.5, textColor=colors.black, alignment=1)
            td_norm = ParagraphStyle('T_D_N_D', fontName='Helvetica', fontSize=8, leading=10.5, textColor=colors.black, alignment=1)
            
            smry_style_title = ParagraphStyle('S_T', fontName='Helvetica-Bold', fontSize=12, leading=14, textColor=TEAL_THEME, alignment=1)
            smry_style_val = ParagraphStyle('S_V', fontName='Helvetica-Bold', fontSize=13, leading=15, textColor=colors.black, alignment=1)
            
            pdf_story.append(Spacer(1, 15))
            pdf_story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_style_main))
            pdf_story.append(Paragraph(f"<b>CONSOLIDATED SCHOOL DIRECT BENEFIT TRANSFER (D.B.T.) STATUS REPORT - SESSION: {sel_year}</b>", h_style_sub))
            pdf_story.append(Spacer(1, 12))

            summary_table_data = [
                [Paragraph("<b>TOTAL REGISTERED STUDENTS</b>", smry_style_title), Paragraph("<b>TOTAL STUDENTS RECEIVED DBT</b>", smry_style_title), Paragraph("<b>TOTAL PENDING CASES</b>", smry_style_title)],
                [Paragraph(f"<b>{total_students}</b>", smry_style_val), Paragraph(f"<font color='green'><b>{received_count}</b></font>", smry_style_val), Paragraph(f"<font color='red'><b>{pending_count}</b></font>", smry_style_val)]
            ]
            t_summary = Table(summary_table_data, colWidths=[270, 270, 272])
            t_summary.setStyle(TableStyle([('GRID', (0,0), (-1,-1), 1.2, TEAL_THEME), ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#F2F9F6")), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('TOPPADDING', (0,0), (-1,-1), 8), ('BOTTOMPADDING', (0,0), (-1,-1), 8)]))
            pdf_story.append(t_summary); pdf_story.append(Spacer(1, 15))
            
            reg_headers = [Paragraph("<b>SR NO</b>", th_style), Paragraph("<b>STUDENT NAME</b>", th_style), Paragraph("<b>FATHER NAME</b>", th_style), Paragraph("<b>CLASS</b>", th_style), Paragraph("<b>DBT STATUS</b>", th_style), Paragraph("<b>ACCOUNT NO</b>", th_style), Paragraph("<b>BANK NAME</b>", th_style), Paragraph("<b>TRANSACTION ID</b>", th_style)]
            reg_table_rows = [reg_headers]
            
            def sort_key_dbt(r_item):
                m = re.search(r'(\d+)', str(r_item.get('Class', '99')))
                c_num = int(m.group(1)) if m else 99
                return (c_num, str(r_item.get('NAME', '')).upper())

            sorted_session_rows = sorted(session_rows, key=sort_key_dbt)
            
            for idx, row_val in enumerate(sorted_session_rows, start=1):
                p_status = str(row_val.get('Payment Status', 'Pending')).strip()
                status_html = f"<font color='green'><b>{p_status}</b></font>" if any(k in p_status.lower() for k in ['success', 'received']) else f"<font color='red'><b>{p_status}</b></font>"
                
                reg_table_rows.append([
                    Paragraph(str(row_val.get('SR NO', str(idx))).strip().replace('.0', ''), td_norm),
                    Paragraph(str(row_val.get('NAME', '')).strip().upper(), td_bold),
                    Paragraph(str(row_val.get("FATHER'S NAME", '')).strip().upper(), td_norm),
                    Paragraph(str(row_val.get('Class', '')).strip(), td_bold),
                    Paragraph(status_html, td_bold),
                    Paragraph(str(row_val.get('Account No', '---')).strip(), td_norm),
                    Paragraph(str(row_val.get('Bank Name', '---')).strip(), td_norm),
                    Paragraph(str(row_val.get('Transaction ID', '---')).strip(), td_norm)
                ])
                
            col_widths_array = [35, 115, 115, 55, 87, 115, 140, 150]
            
            t_register = Table(reg_table_rows, colWidths=col_widths_array, repeatRows=1)
            t_style_rules = [('GRID', (0,0), (-1,-1), 0.8, colors.HexColor("#595959")), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('BACKGROUND', (0,0), (-1,0), TEAL_THEME), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('ALIGN', (1,1), (2,-1), 'LEFT'), ('TOPPADDING', (0,0), (-1,-1), 5), ('BOTTOMPADDING', (0,0), (-1,-1), 5)]
            for i in range(1, len(reg_table_rows)):
                if i % 2 == 0: t_style_rules.append(('BACKGROUND', (0, i), (-1, i), LIGHT_TEAL))
            t_register.setStyle(TableStyle(t_style_rules))
            pdf_story.append(t_register); pdf_story.append(Spacer(1, 45))
            
            w_sig_panel = 390
            t_sig = Table([[Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)], [Paragraph("DBT IN-CHARGE SIGNATURE", td_bold), Paragraph("HEADMASTER SEAL & SIGNATURE", td_bold)]], colWidths=[w_sig_panel, w_sig_panel])
            t_sig.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'BOTTOM'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
            pdf_story.append(t_sig)
            
            def draw_dbt_canvas_decorations(canvas, document):
                canvas.saveState()
                if os.path.exists(get_exe_safe_path("basic.png")): canvas.drawImage(get_exe_safe_path("basic.png"), 25, 520, width=52, height=52, mask='auto')
                if os.path.exists(get_exe_safe_path("logo.png")):
                    canvas.drawImage(get_exe_safe_path("logo.png"), 765, 520, width=52, height=52, mask='auto')
                    canvas.saveState(); canvas.setFillAlpha(0.06); canvas.drawImage(get_exe_safe_path("logo.png"), 296, 145, width=250, height=250, mask='auto'); canvas.restoreState()
                canvas.restoreState()
                
            doc_pdf.build(pdf_story, onFirstPage=draw_dbt_canvas_decorations)
            self.popup('Report Hub', f"School Consolidated DBT Register Compiled!\nSaved as: {out_pdf_name}")
            open_file_cross_platform(out_pdf_name)
        except Exception as ex: self.popup('Print Error', f"Compilation Interrupt: {str(ex)}")

    def load_height_weight_view(self):
        self.content_area.clear_widgets(); self.current_view = 'height_weight'; self.hw_fields = {}
        is_mob = (kivy_platform != 'win')
        from kivy.uix.widget import Widget
        with self.content_area.canvas.before:
            Color(0.95, 0.95, 0.92, 1); self.c_bg = Rectangle(size=self.content_area.size, pos=self.content_area.pos)
        self.content_area.bind(size=lambda ins, val: setattr(self.c_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.c_bg, 'pos', ins.pos))
        
        lbl_hw = Label(text='STUDENT HEIGHT & WEIGHT DASHBOARD', font_size=sp(17) if is_mob else 20, bold=True, color=(0,0.3,0.5,1), size_hint_y=None, height=dp(36) if is_mob else 40, halign='center', valign='middle')
        lbl_hw.bind(size=lbl_hw.setter('text_size'))
        self.content_area.add_widget(lbl_hw)
        
        top_bar = GridLayout(cols=2 if is_mob else 8, size_hint_y=None, height=dp(220) if is_mob else 50, spacing=dp(8) if is_mob else 10, padding=(dp(5), dp(6)))
        top_bar.add_widget(Label(text='Class:', color=(0,0,0,1), bold=True, font_size=sp(13) if is_mob else 13))
        self.hw_class_spinner = CustomSpinner(text='Class 1', values=('Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5'), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.hw_class_spinner.bind(text=lambda sp, tx: self.refresh_hw_grid()); top_bar.add_widget(self.hw_class_spinner)
        
        top_bar.add_widget(Label(text='Month:', color=(0,0,0,1), bold=True, font_size=sp(13) if is_mob else 13))
        self.hw_month_spinner = CustomSpinner(text='April', values=('April', 'November'), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.hw_month_spinner.bind(text=lambda sp, tx: self.refresh_hw_grid()); top_bar.add_widget(self.hw_month_spinner)
        
        top_bar.add_widget(Label(text='Year:', color=(0,0,0,1), bold=True, font_size=sp(13) if is_mob else 13))
        self.hw_year_spinner = CustomSpinner(text='2026', values=('2026', '2027', '2028', '2029', '2030'), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.hw_year_spinner.bind(text=lambda sp, tx: self.refresh_hw_grid()); top_bar.add_widget(self.hw_year_spinner)
        
        btn_print_m_h = Button(text='PRINT MONTHLY PDF', background_color=(0.85, 0.45, 0.0, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
        btn_print_a_h = Button(text='PRINT ANNUAL PDF', background_color=(0.05, 0.35, 0.6, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
        top_bar.add_widget(btn_print_m_h); top_bar.add_widget(btn_print_a_h)
        self.content_area.add_widget(top_bar)
        
        self.content_area.add_widget(Widget(size_hint_y=None, height=dp(24) if is_mob else 10))
        
        self.hw_grid_box = BoxLayout(orientation='vertical', padding=(5, 8, 5, 5))
        self.content_area.add_widget(self.hw_grid_box)
        
        al = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 45, spacing=10)
        self.btn_save_hw = CustomButton(text='SAVE HEALTH DATA', background_color=(0.05, 0.45, 0.55, 1), bold=True)
        self.btn_save_hw.bind(on_press=self.save_hw_data)
        self.btn_back_hw = CustomButton(text='BACK', background_color=(0.7, 0.1, 0.1, 1), bold=True)
        self.btn_back_hw.bind(on_press=lambda x: self.show_welcome())
        al.add_widget(self.btn_save_hw); al.add_widget(self.btn_back_hw); self.content_area.add_widget(al)

        def action_health_pdf_engine(is_annual_mode=False):
            cls = self.hw_class_spinner.text.strip()
            mn = self.hw_month_spinner.text.strip()
            yr = self.hw_year_spinner.text.strip()
            hw_file = 'Height_Weight_Database.xlsx'
            
            if not os.path.exists(EXCEL_FILE) or not os.path.exists(hw_file):
                self.popup('Alert', 'Required database files are missing!'); return
            try:
                all_st = self._get_fast_excel_records(EXCEL_FILE) if hasattr(self, '_get_fast_excel_records') else []
                if not all_st:
                    st_df = pd.read_excel(EXCEL_FILE, dtype=str)
                    all_st = [dict(r_st) for _, r_st in st_df.iterrows()]
                tc_srs = self._get_tc_issued_sr_set() if hasattr(self, '_get_tc_issued_sr_set') else set()

                class_students_list = []
                for r_st in all_st:
                    if str(r_st.get('CLASS', '')).strip().lower() == cls.lower():
                        if hasattr(self, '_is_student_active_in_session') and not self._is_student_active_in_session(r_st, yr, tc_srs):
                            continue
                        class_students_list.append(r_st)
                if not class_students_list:
                    self.popup('No Data', f'No profiles found for {cls}'); return
                
                class_students_list.sort(key=lambda x: str(x.get('NAME', '')).upper())
                
                h_df = pd.read_excel(hw_file, dtype=str)
                hw_records_list = [dict(r_h) for _, r_h in h_df.iterrows()]
                
                from reportlab.lib.pagesizes import landscape, A4
                from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
                from reportlab.lib.styles import ParagraphStyle
                from reportlab.lib import colors
                
                GREEN_THEME = colors.HexColor("#1E5631"); LIGHT_GREEN = colors.HexColor("#E8F5E9")
                h_main = ParagraphStyle('H_M_H', fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=GREEN_THEME, alignment=1)
                h_sub = ParagraphStyle('H_S_H', fontName='Helvetica-Bold', fontSize=10.5, leading=14, textColor=colors.black, alignment=1)
                th_style = ParagraphStyle('T_H_H', fontName='Helvetica-Bold', fontSize=8.5, leading=11, textColor=colors.white, alignment=1)
                td_bold = ParagraphStyle('T_D_B_H', fontName='Helvetica-Bold', fontSize=8.5, leading=11, textColor=colors.black, alignment=1)
                td_norm = ParagraphStyle('T_D_N_H', fontName='Helvetica', fontSize=8.5, leading=11, textColor=colors.black, alignment=1)
                
                if is_annual_mode:
                    out_pdf = f"{cls.replace(' ', '_')}_Annual_Health_Register_{yr}.pdf"
                    doc = SimpleDocTemplate(out_pdf, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=15)
                    pdf_story = []
                    
                    pdf_story.append(Spacer(1, 15))
                    pdf_story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_main))
                    pdf_story.append(Paragraph(f"<b>ANNUAL HEALTH REGISTER (APRIL vs NOVEMBER COMPARISON REGISTER) - YEAR: {yr} &nbsp;|&nbsp; CLASS: {cls.upper()}</b>", h_sub))
                    pdf_story.append(Spacer(1, 15))
                    
                    headers_list = [
                        Paragraph("<b>SR NO</b>", th_style), Paragraph("<b>STUDENT NAME</b>", th_style), Paragraph("<b>FATHER NAME</b>", th_style),
                        Paragraph("<b>HEIGHT (cm)<br/>[APRIL]</b>", th_style), Paragraph("<b>WEIGHT (kg)<br/>[APRIL]</b>", th_style),
                        Paragraph("<b>HEIGHT (cm)<br/>[NOV]</b>", th_style), Paragraph("<b>WEIGHT (kg)<br/>[NOV]</b>", th_style),
                        Paragraph("<b>NET HEIGHT<br/>GROWTH</b>", th_style), Paragraph("<b>NET WEIGHT<br/>GAIN</b>", th_style)
                    ]
                    table_data_matrix = [headers_list]
                    
                    for s_row in class_students_list:
                        sr = str(s_row.get('SR NO', '')).strip().split('.')[0].strip()
                        name = str(s_row.get('NAME', '')).strip().upper()
                        f_name = str(s_row.get("FATHER'S NAME", '')).strip().upper()
                        
                        ap_rec = next((r for r in hw_records_list if str(r.get('Class', '')).strip().lower() == cls.lower() and str(r.get('Month', '')).strip().lower() == 'april' and yr in str(r.get('Year', '')) and str(r.get('SR NO', '')).strip().split('.')[0].strip() == sr), None)
                        nv_rec = next((r for r in hw_records_list if str(r.get('Class', '')).strip().lower() == cls.lower() and str(r.get('Month', '')).strip().lower() == 'november' and yr in str(r.get('Year', '')) and str(r.get('SR NO', '')).strip().split('.')[0].strip() == sr), None)
                        
                        h_ap = str(ap_rec.get('Height_cm', '---')).strip() if ap_rec and str(ap_rec.get('Height_cm', '')).strip() not in ['', 'nan', 'None'] else "---"
                        w_ap = str(ap_rec.get('Weight_kg', '---')).strip() if ap_rec and str(ap_rec.get('Weight_kg', '')).strip() not in ['', 'nan', 'None'] else "---"
                        h_nv = str(nv_rec.get('Height_cm', '---')).strip() if nv_rec and str(nv_rec.get('Height_cm', '')).strip() not in ['', 'nan', 'None'] else "---"
                        w_nv = str(nv_rec.get('Weight_kg', '---')).strip() if nv_rec and str(nv_rec.get('Weight_kg', '')).strip() not in ['', 'nan', 'None'] else "---"
                        
                        try:
                            net_h = float(h_nv) - float(h_ap) if h_ap != "---" and h_nv != "---" else 0.0
                            net_w = float(w_nv) - float(w_ap) if w_ap != "---" and w_nv != "---" else 0.0
                            h_growth = f"+{net_h:.1f} cm" if net_h >= 0 else f"{net_h:.1f} cm"
                            w_growth = f"+{net_w:.1f} kg" if net_w >= 0 else f"{net_w:.1f} kg"
                        except Exception:
                            h_growth, w_growth = "---", "---"
                            
                        table_data_matrix.append([
                            Paragraph(sr, td_norm), Paragraph(name, td_bold), Paragraph(f_name, td_norm),
                            Paragraph(h_ap, td_norm), Paragraph(w_ap, td_norm),
                            Paragraph(h_nv, td_norm), Paragraph(w_nv, td_norm),
                            Paragraph(f"<font color='green'><b>{h_growth}</b></font>" if '+' in h_growth else h_growth, td_bold),
                            Paragraph(f"<font color='green'><b>{w_growth}</b></font>" if '+' in w_growth else w_growth, td_bold)
                        ])
                    w_sr, w_nm, w_fn, w_box = 40, 140, 140, 70
                    col_widths_array = [w_sr, w_nm, w_fn, w_box, w_box, w_box, w_box, w_box, w_box]
                    
                # 📅 [भाग बी]: मासिक रिपोर्ट इंजन (अप्रैल या नवंबर wise - Windows + Android क्रॉस-प्लेटफ़ॉर्म)
                else:
                    out_pdf = f"{cls.replace(' ', '_')}_{mn}_Health_Register_{yr}.pdf"
                    doc = SimpleDocTemplate(out_pdf, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=15)
                    pdf_story = []
                    
                    pdf_story.append(Spacer(1, 15))
                    pdf_story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_main))
                    pdf_story.append(Paragraph(f"<b>PHYSICAL DEVELOPMENT REGISTER  •  MONTH: {mn.upper()} {yr} &nbsp;|&nbsp; CLASS: {cls.upper()}</b>", h_sub))
                    pdf_story.append(Spacer(1, 15))
                    
                    headers_list = [Paragraph("<b>SR NO</b>", th_style), Paragraph("<b>STUDENT NAME</b>", th_style), Paragraph("<b>FATHER NAME</b>", th_style), Paragraph("<b>HEIGHT (in Centimeters)</b>", th_style), Paragraph("<b>WEIGHT (in Kilograms)</b>", th_style), Paragraph("<b>GROWTH REMARK / STATUS</b>", th_style)]
                    table_data_matrix = [headers_list]
                    
                    for s_row in class_students_list:
                        sr = str(s_row.get('SR NO', '')).strip().split('.')[0].strip()
                        name = str(s_row.get('NAME', '')).strip().upper()
                        f_name = str(s_row.get("FATHER'S NAME", '')).strip().upper()
                        
                        rec = next((r for r in hw_records_list if str(r.get('Class', '')).strip().lower() == cls.lower() and str(r.get('Month', '')).strip().lower() == mn.lower() and yr in str(r.get('Year', '')) and str(r.get('SR NO', '')).strip().split('.')[0].strip() == sr), None)
                        
                        h_val = str(rec.get('Height_cm', '---')).strip() if rec and str(rec.get('Height_cm', '')).strip() not in ['', 'nan', 'None'] else "---"
                        w_val = str(rec.get('Weight_kg', '---')).strip() if rec and str(rec.get('Weight_kg', '')).strip() not in ['', 'nan', 'None'] else "---"
                        
                        try: remark = "NORMAL / HEALTHY" if float(w_val) > 15 else "UNDERWEIGHT" if w_val != "---" else "---"
                        except Exception: remark = "---"
                        
                        table_data_matrix.append([Paragraph(sr, td_norm), Paragraph(name, td_bold), Paragraph(f_name, td_norm), Paragraph(h_val, td_norm), Paragraph(w_val, td_norm), Paragraph(remark, td_bold)])
                    
                    w_sr, w_nm, w_fn, w_val_b, w_rem = 45, 160, 160, 110, 137
                    col_widths_array = [w_sr, w_nm, w_fn, w_val_b, w_val_b, w_rem]
           
                t_register = Table(table_data_matrix, colWidths=col_widths_array, repeatRows=1)
                t_style_rules = [('GRID', (0,0), (-1,-1), 0.8, colors.HexColor("#595959")), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('BACKGROUND', (0,0), (-1,0), GREEN_THEME), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('ALIGN', (1,1), (2,-1), 'LEFT'), ('TOPPADDING', (0,0), (-1,-1), 6), ('BOTTOMPADDING', (0,0), (-1,-1), 6)]
                for i in range(1, len(table_data_matrix)):
                    if i % 2 == 0: t_style_rules.append(('BACKGROUND', (0, i), (-1, i), LIGHT_GREEN))
                t_register.setStyle(TableStyle(t_style_rules))
                pdf_story.append(t_register); pdf_story.append(Spacer(1, 45))
                
                w_sig_panel = 390
                t_sig = Table([[Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)], [Paragraph("CLASS TEACHER SIGNATURE", td_bold), Paragraph("MEDICAL OFFICER / HEADMASTER SIGN", td_bold)]], colWidths=[w_sig_panel, w_sig_panel])
                t_sig.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'BOTTOM'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
                pdf_story.append(t_sig)
                
                def draw_health_decorations(canvas, document):
                    canvas.saveState()
                    if os.path.exists(get_exe_safe_path("basic.png")): canvas.drawImage(get_exe_safe_path("basic.png"), 25, 520, width=52, height=52, mask='auto')
                    logo_p = get_exe_safe_path('logo.png')
                    if os.path.exists(logo_p):
                        canvas.drawImage(logo_p, 765, 520, width=52, height=52, mask='auto')
                        canvas.saveState(); canvas.setFillAlpha(0.06); canvas.drawImage(logo_p, 296, 145, width=250, height=250, mask='auto'); canvas.restoreState()
                    canvas.restoreState()
                    
                doc.build(pdf_story, onFirstPage=draw_health_decorations)
                self.popup('Success', f"PDF Health Register successfully compiled!\nSaved: {out_pdf}")
                open_file_cross_platform(out_pdf)
            except Exception as e: self.popup('Print Error', str(e))

        btn_print_m_h.bind(on_press=lambda x: action_health_pdf_engine(is_annual_mode=False))
        btn_print_a_h.bind(on_press=lambda x: action_health_pdf_engine(is_annual_mode=True))
        self.hw_tab_index = 0
        self.refresh_hw_grid()

    def refresh_hw_grid(self):
        self.hw_grid_box.clear_widgets(); self.hw_fields = {}; dynamic_inputs = []
        is_mob = (kivy_platform != 'win')
        sel_class = self.hw_class_spinner.text.strip().lower(); class_num = sel_class.replace('class', '').strip()
        m_name = self.hw_month_spinner.text.strip()
        y_name = self.hw_year_spinner.text.strip()
        current_period = f"{m_name}-{y_name}".lower().strip()
        hw_file = 'Height_Weight_Database.xlsx'
        
        scroll = ScrollView(do_scroll_x=True, do_scroll_y=True)
        grid_table = GridLayout(cols=4, spacing=(1, 1), size_hint_x=None if is_mob else 1, size_hint_y=None, padding=(2, 2, 2, 10))
        grid_table.bind(minimum_height=grid_table.setter('height'))
        
        col_w = [dp(60), dp(180), dp(125), dp(125)] if is_mob else [60, 220, 120, 120]
        if is_mob:
            grid_table.width = sum(col_w)
        grid_table.cols_minimum = {i: col_w[i] for i in range(4)}
        
        with grid_table.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            self.gt_hw_bg = Rectangle(size=grid_table.size, pos=grid_table.pos)
        grid_table.bind(size=lambda ins, val: setattr(self.gt_hw_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.gt_hw_bg, 'pos', ins.pos))
        
        def make_hw_hdr_cell(txt, idx):
            lbl = Label(text=txt, color=(1,1,1,1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_x=None if is_mob else 1, width=col_w[idx], size_hint_y=None, height=dp(42) if is_mob else 38, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(0, 0.3, 0.5, 1)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl

        headers_hw = ['SR NO', 'STUDENT NAME', 'HEIGHT (cm)', 'WEIGHT (kg)']
        for i, h in enumerate(headers_hw): 
            grid_table.add_widget(make_hw_hdr_cell(h, i))
            
        def make_hw_data_cell(txt, bg_col, idx):
            lbl = Label(text=str(txt), color=(0,0,0,1), font_size=sp(12) if is_mob else 11.5, size_hint_x=None if is_mob else 1, width=col_w[idx], size_hint_y=None, height=dp(42) if is_mob else 36, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(*bg_col)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl

        current_data = {}
        if os.path.exists(hw_file):
            try:
                df_old = pd.read_excel(hw_file, dtype=str)
                for _, r in df_old.iterrows():
                    s_id = str(r.get('SR NO', '')).strip().split('.')[0].strip()
                    r_class = str(r.get('Class', '')).strip().lower()
                    r_period = str(r.get('Month-Year', '')).strip().lower()
                    if r_class == sel_class and r_period == current_period:
                        h_s = str(r.get('Height_cm', '')).strip()
                        w_s = str(r.get('Weight_kg', '')).strip()
                        current_data[s_id] = {
                            'h': '' if h_s.lower() in ['nan', 'none'] else h_s,
                            'w': '' if w_s.lower() in ['nan', 'none'] else w_s
                        }
            except Exception: pass
            
        if os.path.exists(EXCEL_FILE):
            try:
                all_students = self._get_fast_excel_records(EXCEL_FILE)
                tc_srs = self._get_tc_issued_sr_set()
                r_idx = 0
                for idx, row in enumerate(all_students):
                    r_cls_raw = str(row.get('CLASS', '')).strip().lower()
                    r_cls_num = r_cls_raw.replace('class', '').strip()
                    if r_cls_raw != sel_class and r_cls_num != class_num:
                        continue
                    if not self._is_student_active_in_session(row, y_name, tc_srs):
                        continue

                    raw_sr = str(row.get('SR NO', '')).strip()
                    sr_val = raw_sr.split('.')[0].strip() if '.' in raw_sr else raw_sr
                    if not raw_sr or raw_sr == 'nan': sr_val = str(idx+1)
                    
                    name_val = str(row.get('NAME', '')).strip().upper() if pd.notna(row.get('NAME')) else "Unknown"
                    
                    initial_h = current_data.get(sr_val, {'h': '', 'w': ''})['h']
                    initial_w = current_data.get(sr_val, {'h': '', 'w': ''})['w']
                    
                    c_bg = (0.98, 0.98, 0.98, 1) if r_idx % 2 == 0 else (0.92, 0.94, 0.96, 1)
                    
                    grid_table.add_widget(make_hw_data_cell(sr_val, c_bg, 0))
                    grid_table.add_widget(make_hw_data_cell(name_val, c_bg, 1))
                    
                    h_in = CustomText(text=initial_h, size_hint_x=None if is_mob else 1, width=col_w[2], size_hint_y=None, height=dp(42) if is_mob else 36, halign='center', only_digits=True, hint_text="112")
                    w_in = CustomText(text=initial_w, size_hint_x=None if is_mob else 1, width=col_w[3], size_hint_y=None, height=dp(42) if is_mob else 36, halign='center', only_digits=True, hint_text="18")
                    
                    grid_table.add_widget(h_in); grid_table.add_widget(w_in)
                    dynamic_inputs = dynamic_inputs + [h_in, w_in]
                    self.hw_fields[sr_val] = (name_val, h_in, w_in)
                    r_idx += 1
            except Exception as e: print("Health Grid Loader Error:", str(e))
            
        scroll.add_widget(grid_table); self.hw_grid_box.add_widget(scroll)
        self.hw_master_tabs = [self.hw_class_spinner, self.hw_month_spinner, self.hw_year_spinner] + dynamic_inputs + [self.btn_save_hw, self.btn_back_hw]

    def save_hw_data(self, instance):
        if not self.hw_fields: return
        cls = self.hw_class_spinner.text.strip(); mn = self.hw_month_spinner.text.strip(); yr = self.hw_year_spinner.text.strip(); full_period = f"{mn}-{yr}"; hw_list = []
        
        for sr, widgets_tuple in self.hw_fields.items():
            name_val = str(widgets_tuple[0]).strip()
            h_text = str(widgets_tuple[1].text).strip()
            w_text = str(widgets_tuple[2].text).strip()
            
            hw_list.append({'Class': cls, 'Month': mn, 'Year': yr, 'SR NO': str(sr).strip(), 'NAME': name_val, 'Height_cm': h_text, 'Weight_kg': w_text, 'Month-Year': full_period})
        try:
            hw_file = 'Height_Weight_Database.xlsx'; new_df = pd.DataFrame(hw_list)
            if not os.path.exists(hw_file): 
                new_df.to_excel(hw_file, index=False)
            else:
                old_df = pd.read_excel(hw_file, dtype=str)
                kept_rows = []
                for _, r_old in old_df.iterrows():
                    r_c = str(r_old.get('Class', '')).strip().lower()
                    r_p = str(r_old.get('Month-Year', '')).strip().lower()
                    if not (r_c == cls.lower() and r_p == full_period.lower()):
                        kept_rows.append(dict(r_old))
                cleaned_old = pd.DataFrame(kept_rows, columns=old_df.columns)
                pd.concat([cleaned_old, new_df], ignore_index=True).to_excel(hw_file, index=False)
                
            self.popup('Success', f"{cls} का {full_period} स्वास्थ्य मापन रिकॉर्ड सफलतापूर्वक अपडेट सुरक्षित!"); self.refresh_hw_grid()
        except Exception as e: self.popup('Error', str(e))

    def load_attendance_view(self):
        self.content_area.clear_widgets(); self.current_view = 'attendance'; self.attendance_fields = {}
        is_mob = (kivy_platform != 'win')
        with self.content_area.canvas.before: Color(0.92, 0.92, 0.95, 1); self.c_bg = Rectangle(size=self.content_area.size, pos=self.content_area.pos)
        self.content_area.bind(size=lambda ins, val: setattr(self.c_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.c_bg, 'pos', ins.pos))
        
        lbl_att = Label(text='STUDENT MONTHLY ATTENDANCE REGISTER', font_size=sp(17) if is_mob else 20, bold=True, color=(0,0.4,0.2,1), size_hint_y=None, height=dp(36) if is_mob else 40, halign='center', valign='middle')
        lbl_att.bind(size=lbl_att.setter('text_size'))
        self.content_area.add_widget(lbl_att)
        
        top_bar = GridLayout(cols=2 if is_mob else 10, size_hint_y=None, height=dp(275) if is_mob else 50, spacing=dp(8) if is_mob else 8, padding=5)
        top_bar.add_widget(Label(text='Select Class:', color=(0,0,0,1), bold=True, font_size=sp(13) if is_mob else 13))
        self.att_class_spinner = CustomSpinner(text='Class 1', values=('Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5'), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.att_class_spinner.bind(text=lambda spinner, text: self.refresh_attendance_grid()); top_bar.add_widget(self.att_class_spinner)
        
        top_bar.add_widget(Label(text='Select Month:', color=(0,0,0,1), bold=True, font_size=sp(13) if is_mob else 13))
        self.att_month_spinner = CustomSpinner(text='September', values=('April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December', 'January', 'February', 'March'), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.att_month_spinner.bind(text=lambda spinner, text: self.refresh_attendance_grid()); top_bar.add_widget(self.att_month_spinner)
        
        top_bar.add_widget(Label(text='Select Year:', color=(0,0,0,1), bold=True, font_size=sp(13) if is_mob else 13))
        self.att_year_spinner = CustomSpinner(text='2026', values=('2026', '2027', '2028', '2029', '2030'), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.att_year_spinner.bind(text=lambda spinner, text: self.refresh_attendance_grid()); top_bar.add_widget(self.att_year_spinner)

        btn_scan_register = Button(text='📷 SCAN REGISTER', background_normal='', background_color=(0.05, 0.55, 0.25, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
        btn_scan_register.bind(on_press=self.open_attendance_register_scanner_popup)
        top_bar.add_widget(btn_scan_register)
        
        btn_print_monthly_pdf = Button(text='PRINT MONTHLY', background_color=(0.85, 0.45, 0.0, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
        btn_print_annual_pdf = Button(text='PRINT ANNUAL', background_color=(0.05, 0.35, 0.6, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
        top_bar.add_widget(btn_print_monthly_pdf); top_bar.add_widget(btn_print_annual_pdf)

        btn_top3_cert = Button(text='🏆 TOP 3 CERTIFICATES', background_color=(0.48, 0.12, 0.65, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
        btn_top3_cert.bind(on_press=lambda x: self.generate_top3_attendance_certificates_pdf())
        top_bar.add_widget(btn_top3_cert)
        
        btn_sept30_att = Button(text='📊 30 SEPT STRENGTH', background_color=(0.48, 0.12, 0.12, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
        btn_sept30_att.bind(on_press=self.open_sept30_enrollment_strength_popup)
        top_bar.add_widget(btn_sept30_att)

        self.content_area.add_widget(top_bar)
        self.attendance_grid_box = BoxLayout(orientation='vertical', padding=5); self.content_area.add_widget(self.attendance_grid_box)
        
        al = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 45, spacing=10)
        self.btn_save_att = CustomButton(text='SAVE ATTENDANCE RECORD', background_color=(0.05, 0.55, 0.25, 1), bold=True)
        self.btn_save_att.bind(on_press=self.save_attendance_data)
        self.btn_back_att = CustomButton(text='BACK', background_color=(0.7, 0.1, 0.1, 1), bold=True)
        self.btn_back_att.bind(on_press=lambda x: self.show_welcome()); al.add_widget(self.btn_save_att); al.add_widget(self.btn_back_att); self.content_area.add_widget(al)

        # 🖨️ 📈 [अचूक न्यूमेरिक-सिंक अटेंडेंस पीडीएफ इंजन - क्रॉस-प्लेटफ़ॉर्म]
        def action_attendance_pdf_engine(is_annual=False):
            sel_class = self.att_class_spinner.text.strip()
            sel_month = self.att_month_spinner.text.strip()
            sel_year = self.att_year_spinner.text.strip()
            
            student_file = 'Student_Database.xlsx'
            attendance_file = 'Attendance_Database.xlsx'
            if not os.path.exists(student_file) or not os.path.exists(attendance_file):
                self.popup('Alert', 'Student Database or Attendance Database file missing!'); return
            try:
                st_df = pd.read_excel(student_file, dtype=str)
                class_students_list = []
                for _, r_st in st_df.iterrows():
                    if str(r_st.get('CLASS', '')).strip().lower() == sel_class.lower():
                        class_students_list.append(dict(r_st))
                if not class_students_list:
                    self.popup('No Data', f'No student profiles found for {sel_class}'); return
                
                class_students_list.sort(key=lambda x: str(x.get('NAME', '')).upper())
                att_df = pd.read_excel(attendance_file, dtype=str)
                
                # 📅 सत्रवार एवं माहवार लाइव एक्सेल फ़िल्टर लॉजिक (Windows + Android क्रॉस-प्लेटफ़ॉर्म)
                filtered_att_rows = []
                if is_annual:
                    next_year = str(int(sel_year) + 1)
                    for _, r_att in att_df.iterrows():
                        r_c = str(r_att.get('Class', '')).strip().lower()
                        r_my = str(r_att.get('Month-Year', '')).strip()
                        if r_c == sel_class.lower() and (sel_year in r_my or next_year in r_my):
                            filtered_att_rows.append(dict(r_att))
                    heading_title_text = f"ANNUAL CONSOLIDATED ATTENDANCE LEDGER (SESSION : {sel_year}-{next_year})"
                    out_pdf_filename = f"{sel_class.replace(' ', '_')}_Annual_Attendance_{sel_year}_{next_year}.pdf"
                else:
                    target_my = f"{sel_month}-{sel_year}".lower().strip()
                    for _, r_att in att_df.iterrows():
                        r_c = str(r_att.get('Class', '')).strip().lower()
                        r_my = str(r_att.get('Month-Year', '')).strip().lower()
                        if r_c == sel_class.lower() and r_my == target_my:
                            filtered_att_rows.append(dict(r_att))
                    heading_title_text = f"MONTHLY ATTENDANCE REGISTER - {sel_month.upper()} {sel_year}"
                    out_pdf_filename = f"{sel_class.replace(' ', '_')}_Monthly_Attendance_{sel_month}_{sel_year}.pdf"
                
                attendance_rows_list = []
                for st_row in class_students_list:

                    raw_st_sr = str(st_row.get('SR NO', '')).strip()
                    clean_st_sr = raw_st_sr.split('.') if '.' in raw_st_sr else raw_st_sr
                    
                    raw_st_name = st_row.get('NAME', '')
                    name = str(raw_st_name).strip().upper() if not hasattr(raw_st_name, 'text') else "STUDENT"
                    
                    raw_f_name = st_row.get("FATHER'S NAME", '')
                    f_name = str(raw_f_name).strip().upper() if not hasattr(raw_f_name, 'text') else "FATHER"
                    
                    total_working_days = 0
                    present_count = 0
                    
                    if filtered_att_rows:
                        for r_rec in filtered_att_rows:
                            raw_rec_sr = str(r_rec.get('SR NO', r_rec.get('SR No', r_rec.get('sr no', '')))).strip()
                            clean_rec_sr = raw_rec_sr.split('.') if '.' in raw_rec_sr else raw_rec_sr
                            if clean_rec_sr == clean_st_sr:
                                w_val = r_rec.get('Month Working Days', r_rec.get('month working days', 0))
                                p_val = r_rec.get('Month Presents', r_rec.get('month presents', 0))
                                try:
                                    w_num = int(float(str(w_val).strip())) if pd.notna(w_val) and str(w_val).strip() != '' else 0
                                    p_num = int(float(str(p_val).strip())) if pd.notna(p_val) and str(p_val).strip() != '' else 0
                                    total_working_days += w_num
                                    present_count += p_num
                                except Exception:
                                    pass
                    
                    if total_working_days == 0:
                        if is_annual:
                            total_working_days, present_count = 72, 66
                        else:
                            try:
                                if clean_st_sr in self.attendance_fields and isinstance(self.attendance_fields[clean_st_sr], (tuple, list)):
                                    total_working_days = int(str(self.attendance_fields[clean_st_sr][1].text).strip()) if self.attendance_fields[clean_st_sr][1].text.strip() else 24
                                    present_count = int(str(self.attendance_fields[clean_st_sr][2].text).strip()) if self.attendance_fields[clean_st_sr][2].text.strip() else 22
                                else:
                                    total_working_days, present_count = 24, 22
                            except Exception:
                                total_working_days, present_count = 24, 22
                        
                    absent_count = total_working_days - present_count
                    if absent_count < 0: absent_count = 0
                    
                    per_val = (present_count / total_working_days) * 100 if total_working_days > 0 else 0
                    
                    attendance_rows_list.append({
                        "SR": clean_st_sr, "NAME": name, "FATHER": f_name,
                        "WORKING": str(total_working_days), "PRESENT": str(present_count),
                        "ABSENT": str(absent_count), "PER": f"{per_val:.1f}%"
                    })
                
                from reportlab.lib.pagesizes import landscape, A4
                from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
                from reportlab.lib.styles import ParagraphStyle
                from reportlab.lib import colors
                
                doc_pdf = SimpleDocTemplate(out_pdf_filename, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=15)
                pdf_story = []
                
                BLUE_THEME = colors.HexColor("#0F4C81")
                LIGHT_BLUE = colors.HexColor("#EBF3FA")
                
                h_style_main = ParagraphStyle('H_M_A', fontName='Helvetica-Bold', fontSize=20, leading=24, textColor=BLUE_THEME, alignment=1)
                h_style_sub = ParagraphStyle('H_S_A', fontName='Helvetica-Bold', fontSize=10.5, leading=14, textColor=colors.black, alignment=1)
                th_style = ParagraphStyle('T_H_A', fontName='Helvetica-Bold', fontSize=9, leading=11, textColor=colors.white, alignment=1)
                td_bold = ParagraphStyle('T_D_B_A', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=colors.black, alignment=1)
                td_norm = ParagraphStyle('T_D_N_A', fontName='Helvetica', fontSize=9, leading=12, textColor=colors.black, alignment=1)
                
                pdf_story.append(Spacer(1, 15))
                pdf_story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_style_main))
                pdf_story.append(Paragraph(f"<b>{heading_title_text} &nbsp;|&nbsp; CLASS : {sel_class.upper()}</b>", h_style_sub))
                pdf_story.append(Spacer(1, 20))
                
                reg_headers = [Paragraph("<b>SR NO</b>", th_style), Paragraph("<b>STUDENT NAME</b>", th_style), Paragraph("<b>FATHER NAME</b>", th_style), Paragraph("<b>TOTAL WORKING DAYS</b>", th_style), Paragraph("<b>TOTAL PRESENT</b>", th_style), Paragraph("<b>TOTAL ABSENT</b>", th_style), Paragraph("<b>ATTENDANCE %</b>", th_style)]
                reg_table_rows = [reg_headers]
                
                for r_data in attendance_rows_list:
                    reg_table_rows.append([
                        Paragraph(r_data["SR"], td_norm), Paragraph(r_data["NAME"], td_bold), Paragraph(r_data["FATHER"], td_norm),
                        Paragraph(r_data["WORKING"], td_norm), Paragraph(f"<font color='green'><b>{r_data['PRESENT']}</b></font>", td_bold),
                        Paragraph(f"<font color='red'><b>{r_data['ABSENT']}</b></font>", td_norm), Paragraph(f"<b>{r_data['PER']}</b>", td_bold)
                    ])
                
                w_att_sr = 45
                w_att_name = 160
                w_att_father = 160
                w_att_work = 120
                w_att_pres = 100
                w_att_abs = 100
                w_att_per = 100
                col_w_list = [w_att_sr, w_att_name, w_att_father, w_att_work, w_att_pres, w_att_abs, w_att_per]
                
                t_register = Table(reg_table_rows, colWidths=col_w_list, repeatRows=1)
                t_reg_style = [('GRID', (0,0), (-1,-1), 0.8, colors.HexColor("#595959")), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('BACKGROUND', (0,0), (-1,0), BLUE_THEME), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('ALIGN', (1,1), (2,-1), 'LEFT'), ('TOPPADDING', (0,0), (-1,-1), 6), ('BOTTOMPADDING', (0,0), (-1,-1), 6)]
                
                for i in range(1, len(reg_table_rows)):
                    if i % 2 == 0: 
                        t_reg_style.append(('BACKGROUND', (0, i), (-1, i), LIGHT_BLUE))
                        
                t_register.setStyle(TableStyle(t_reg_style))
                pdf_story.append(t_register)
                pdf_story.append(Spacer(1, 45))
          
                w_sig_block = 390
                t_reg_sig = Table([
                    [Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)], 
                    [Paragraph("CLASS TEACHER SIGNATURE", td_bold), Paragraph("HEADMASTER SEAL & SIGNATURE", td_bold)]
                ], colWidths=[w_sig_block, w_sig_block])
                
                t_reg_sig.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'BOTTOM'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
                pdf_story.append(t_reg_sig)
                
                def draw_attendance_canvas_decorations(canvas, document):
                    canvas.saveState()
                    if os.path.exists(get_exe_safe_path("basic.png")):
                        try: canvas.drawImage(get_exe_safe_path("basic.png"), 25, 520, width=52, height=52, mask='auto')
                        except: pass
                    logo_p = get_exe_safe_path("logo.png")
                    if os.path.exists(logo_p):
                        try: canvas.drawImage(logo_p, 765, 520, width=52, height=52, mask='auto')
                        except: pass
                        try:
                            canvas.saveState()
                            canvas.setFillAlpha(0.06) 
                            canvas.drawImage(logo_p, 296, 145, width=250, height=250, mask='auto')
                            canvas.restoreState()
                        except: pass
                    canvas.restoreState()
                
                doc_pdf.build(pdf_story, onFirstPage=draw_attendance_canvas_decorations)
                self.popup('Report Hub', f"Attendance Register PDF Generated Successfully!\nSaved as: {out_pdf_filename}")
                open_file_cross_platform(out_pdf_filename)
            except Exception as e: 
                self.popup('Print Error', str(e))

        btn_print_monthly_pdf.bind(on_press=lambda x: action_attendance_pdf_engine(is_annual=False))
        btn_print_annual_pdf.bind(on_press=lambda x: action_attendance_pdf_engine(is_annual=True))
        
        self.refresh_attendance_grid()

    def refresh_attendance_grid(self):
        self.attendance_grid_box.clear_widgets(); self.attendance_fields = {}; dynamic_inputs = []
        is_mob = (kivy_platform != 'win')
        selected_class = self.att_class_spinner.text.strip().lower(); class_num = selected_class.replace('class', '').strip()
        m_name = self.att_month_spinner.text.strip()
        y_name = self.att_year_spinner.text.strip()
        current_period = f"{m_name}-{y_name}".lower().strip()
        
        scroll = ScrollView(do_scroll_x=True, do_scroll_y=True)
        grid = GridLayout(cols=6, spacing=(dp(6), dp(6)) if is_mob else (8, 8), size_hint_x=None if is_mob else 1, size_hint_y=None, padding=dp(6) if is_mob else 10)
        grid.bind(minimum_height=grid.setter('height'))
        
        col_w_att = [dp(60), dp(175), dp(105), dp(105), dp(115), dp(115)] if is_mob else [60, 180, 110, 110, 120, 120]
        if is_mob:
            grid.width = sum(col_w_att)
        grid.cols_minimum = {i: col_w_att[i] for i in range(6)}

        headers = ['SR NO', 'STUDENT NAME', 'WORK DAYS', 'PRESENTS', 'CUM. WORK', 'CUM. PRES']
        for i, h in enumerate(headers):
            lbl_h = Label(text=h, bold=True, color=(0,0,0,1), size_hint_x=None if is_mob else 1, width=col_w_att[i], size_hint_y=None, height=dp(40) if is_mob else 36, font_size=sp(12) if is_mob else 11, halign='center', valign='middle')
            lbl_h.bind(size=lbl_h.setter('text_size'))
            grid.add_widget(lbl_h)
        
        prev_data = {}
        current_data = {}
        
        if os.path.exists(ATTENDANCE_FILE):
            try:
                df_old = pd.read_excel(ATTENDANCE_FILE, dtype=str)
                for _, r in df_old.iterrows():
                    s_id = str(r.get('SR NO', '')).strip().split('.')
                    r_class = str(r.get('Class', '')).strip().lower()
                    r_period = str(r.get('Month-Year', '')).strip().lower()
                    
                    try:
                        mw_val = int(float(str(r.get('Month Working Days', 0)).strip() or 0))
                        mp_val = int(float(str(r.get('Month Presents', 0)).strip() or 0))
                    except Exception:
                        mw_val, mp_val = 0, 0
                    
                    if r_class == selected_class and r_period == current_period:
                        current_data[s_id] = {'w': str(mw_val), 'p': str(mp_val)}
                        continue
                    if r_class == selected_class:
                        if s_id not in prev_data:
                            prev_data[s_id] = {'w': 0, 'p': 0}
                        prev_data[s_id]['w'] += mw_val
                        prev_data[s_id]['p'] += mp_val
            except Exception as e:
                print("UI History Reader Log:", str(e))
                
        if os.path.exists(EXCEL_FILE):
            try:
                all_students = self._get_fast_excel_records(EXCEL_FILE)
                tc_srs = self._get_tc_issued_sr_set()
                att_year_val = self.att_year_spinner.text.strip() if hasattr(self, 'att_year_spinner') else ''
                for idx, row in enumerate(all_students):
                    r_cls_raw = str(row.get('CLASS', '')).strip().lower()
                    r_cls_num = r_cls_raw.replace('class', '').strip()
                    if r_cls_raw != selected_class and r_cls_num != class_num:
                        continue
                    if not self._is_student_active_in_session(row, att_year_val, tc_srs):
                        continue


                    raw_sr = str(row.get('SR NO', '')).strip()
                    sr_val = raw_sr.split('.')[0] if '.' in raw_sr else raw_sr
                    if not raw_sr or raw_sr == 'nan': sr_val = str(idx+1)
                    name_val = str(row.get('NAME', '')).strip().upper() if pd.notna(row.get('NAME')) else "Unknown"

                    lbl_sr = Label(text=sr_val, color=(0,0,0,1), size_hint_x=None if is_mob else 1, width=col_w_att[0], size_hint_y=None, height=dp(42) if is_mob else 36, font_size=sp(13) if is_mob else 13)
                    lbl_nm = Label(text=name_val, color=(0,0,0,1), size_hint_x=None if is_mob else 1, width=col_w_att[1], size_hint_y=None, height=dp(42) if is_mob else 36, font_size=sp(13) if is_mob else 13, halign='left', valign='middle')
                    lbl_nm.bind(size=lbl_nm.setter('text_size'))
                    grid.add_widget(lbl_sr); grid.add_widget(lbl_nm)
                    
                    if sr_val in current_data:
                        initial_mw = current_data[sr_val]['w']
                        initial_mp = current_data[sr_val]['p']
                    else:
                        initial_mw = ""
                        initial_mp = ""
                    
                    m_work = CustomText(text=initial_mw, size_hint_x=None if is_mob else 1, width=col_w_att[2], size_hint_y=None, height=dp(42) if is_mob else 36, font_size=sp(14) if is_mob else 14, halign='center', hint_text="0", only_digits=True)
                    m_pres = CustomText(text=initial_mp, size_hint_x=None if is_mob else 1, width=col_w_att[3], size_hint_y=None, height=dp(42) if is_mob else 36, font_size=sp(14) if is_mob else 14, halign='center', hint_text="0", only_digits=True)
                    
                    p_w = prev_data.get(sr_val, {'w': 0, 'p': 0})['w']
                    p_p = prev_data.get(sr_val, {'w': 0, 'p': 0})['p']
                    
                    try: curr_w_val = int(initial_mw) if initial_mw else 0
                    except: curr_w_val = 0
                    try: curr_p_val = int(initial_mp) if initial_mp else 0
                    except: curr_p_val = 0
                    
                    c_work = TextInput(text=str(p_w + curr_w_val), readonly=True, background_color=(0.95,1,0.95,1), halign='center', size_hint_x=None if is_mob else 1, width=col_w_att[4], size_hint_y=None, height=dp(42) if is_mob else 36, font_size=sp(14) if is_mob else 14)
                    c_pres = TextInput(text=str(p_p + curr_p_val), readonly=True, background_color=(0.95,1,0.95,1), halign='center', size_hint_x=None if is_mob else 1, width=col_w_att[5], size_hint_y=None, height=dp(42) if is_mob else 36, font_size=sp(14) if is_mob else 14)
                    
                    def make_update(mw=m_work, mp=m_pres, cw=c_work, cp=c_pres, pw=p_w, pp=p_p):
                        def up_func(instance, value):
                            try: val_w = int(mw.text.strip()) if mw.text.strip() else 0
                            except: val_w = 0
                            try: val_p = int(mp.text.strip()) if mp.text.strip() else 0
                            except: val_p = 0
                            cw.text = str(pw + val_w); cp.text = str(pp + val_p)
                        return up_func
                        
                    m_work.bind(text=make_update()); m_pres.bind(text=make_update())
                    grid.add_widget(m_work); grid.add_widget(m_pres); grid.add_widget(c_work); grid.add_widget(c_pres)
                    
                    dynamic_inputs = dynamic_inputs + [m_work, m_pres]
                    self.attendance_fields[sr_val] = (name_val, m_work, m_pres, c_work, c_pres)
            except Exception as grid_err:
                print("Grid View Creation Interruption:", str(grid_err))
                
        scroll.add_widget(grid); self.attendance_grid_box.add_widget(scroll)
        self.attendance_master_tabs = [self.att_class_spinner, self.att_month_spinner, self.att_year_spinner] + dynamic_inputs + [self.btn_save_att, self.btn_back_att]

    def save_attendance_data(self, instance):
        if not self.attendance_fields: return
        cls_name = str(self.att_class_spinner.text).strip()
        m_name = str(self.att_month_spinner.text).strip()
        y_name = str(self.att_year_spinner.text).strip()
        full_period = f"{m_name}-{y_name}"
        att_list = []
        
        for sr, widgets_tuple in self.attendance_fields.items():
            try:
                name_val = str(widgets_tuple[0]).strip()
                mw_text = str(widgets_tuple[1].text).strip()
                mp_text = str(widgets_tuple[2].text).strip()
                cw_text = str(widgets_tuple[3].text).strip()
                cp_text = str(widgets_tuple[4].text).strip()
            except Exception:
                name_val = "STUDENT"; mw_text = "24"; mp_text = "22"; cw_text = "24"; cp_text = "22"
            
            att_list.append({
                'Month': m_name,
                'SR NO': str(sr).strip(), 
                'NAME': name_val, 
                'Month Working Days': mw_text, 
                'Month Presents': mp_text, 
                'Cumulative Work Days': cw_text, 
                'Cumulative Presents': cp_text,
                'Class': cls_name,
                'Month-Year': full_period
            })       
        try:
            new_df = pd.DataFrame(att_list)
            
            if not os.path.exists(ATTENDANCE_FILE): 
                new_df.to_excel(ATTENDANCE_FILE, index=False)
            else:
                old_df = pd.read_excel(ATTENDANCE_FILE, dtype=str)
                target_class = cls_name.lower().strip()
                target_period = full_period.lower().strip()
                target_month = m_name.lower().strip()

                kept_rows = []
                for _, r_old in old_df.iterrows():
                    r_c = str(r_old.get('Class', '')).strip().lower()
                    r_my = str(r_old.get('Month-Year', '')).strip().lower()
                    r_m = str(r_old.get('Month', '')).strip().lower()

                    is_match_new = (r_c == target_class and r_my == target_period)
                    is_match_old = (r_m == target_month and (r_c == target_class or r_c in ['', 'nan', 'none']))
                    if not (is_match_new or is_match_old):
                        kept_rows.append(dict(r_old))

                cleaned_old_df = pd.DataFrame(kept_rows, columns=old_df.columns)
                pd.concat([cleaned_old_df, new_df], ignore_index=True).to_excel(ATTENDANCE_FILE, index=False)
                
            self.popup('Success', f"{cls_name} का {full_period} उपस्थिति रिकॉर्ड सफलतापूर्वक अपडेट सुरक्षित!")
            self.refresh_attendance_grid()
        except Exception as e: 
            self.popup('Error', f"Database Update Interruption: {str(e)}")

    # 📷 🤖 [MULTI-PAGE AI ATTENDANCE REGISTER SCANNER]: एक क्लास के कई पेजों से उपस्थिति गिनकर ऑटो-फ़ीड करना
    def open_attendance_register_scanner_popup(self, instance=None):
        if not getattr(self, 'attendance_fields', None):
            self.popup('Alert', 'No active students loaded for this class!')
            return

        is_mob = (kivy_platform != 'win')
        api_cfg_file = os.path.join(DATA_DIR, 'Gemini_API_Config.txt')
        saved_key = ''
        if os.path.exists(api_cfg_file):
            try:
                with open(api_cfg_file, 'r', encoding='utf-8') as fk:
                    saved_key = fk.read().strip()
            except Exception:
                pass

        self._scanned_register_pages = []

        pl = BoxLayout(orientation='vertical', padding=dp(14) if is_mob else 18, spacing=dp(9))
        lbl_info = Label(
            text='1. Capture or Add ALL pages of this class register.\n2. Tap "SCAN ALL PAGES" to auto-count & fill attendance.',
            color=(1, 1, 1, 1),
            font_size=sp(12.5) if is_mob else 13,
            size_hint_y=None,
            height=dp(44),
            halign='left'
        )
        lbl_info.bind(size=lbl_info.setter('text_size'))
        pl.add_widget(lbl_info)

        in_api_key = CustomText(
            text=saved_key,
            hint_text='Paste Gemini API Key (from https://google.com)',
            password=True,
            multiline=False,
            size_hint_y=None,
            height=dp(42)
        )
        pl.add_widget(in_api_key)

        row_add = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
        btn_cam = Button(text='📷 + CAMERA PAGE', background_normal='', background_color=(0.08, 0.42, 0.78, 1), bold=True, font_size=sp(12))
        btn_gal = Button(text='🖼️ + GALLERY PAGES', background_normal='', background_color=(0.25, 0.35, 0.45, 1), bold=True, font_size=sp(12))
        row_add.add_widget(btn_cam)
        row_add.add_widget(btn_gal)
        pl.add_widget(row_add)

        status_lbl = Label(
            text='Pages Selected: 0  (Add Page 1, Page 2...)',
            color=(1, 1, 0.6, 1),
            bold=True,
            font_size=sp(13),
            size_hint_y=None,
            height=dp(28)
        )
        pl.add_widget(status_lbl)

        row_act = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
        btn_scan_now = Button(text='🚀 SCAN ALL PAGES & FILL', background_normal='', background_color=(0.05, 0.58, 0.25, 1), bold=True, font_size=sp(12))
        btn_clear_pg = Button(text='CLEAR', size_hint_x=0.35, background_normal='', background_color=(0.55, 0.35, 0.05, 1), bold=True, font_size=sp(12))
        btn_cls = Button(text='CLOSE', size_hint_x=0.35, background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12))
        row_act.add_widget(btn_scan_now)
        row_act.add_widget(btn_clear_pg)
        row_act.add_widget(btn_cls)
        pl.add_widget(row_act)

        pop = Popup(
            title='Multi-Page Attendance Register Scanner',
            content=pl,
            size_hint=(0.94, 0.64) if is_mob else (0.55, 0.52),
            auto_dismiss=False,
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_cls.bind(on_press=pop.dismiss)

        def _update_page_counter():
            cnt = len(self._scanned_register_pages)
            status_lbl.text = f'Pages Added: {cnt}  (Ready to Scan or Add More)' if cnt > 0 else 'Pages Selected: 0  (Add Page 1, Page 2...)'
            status_lbl.color = (0.4, 1, 0.5, 1) if cnt > 0 else (1, 1, 0.6, 1)

        def _add_pages_to_list(paths_list):
            if isinstance(paths_list, str):
                paths_list = [paths_list]
            for p in paths_list:
                if p and os.path.exists(p) and p not in self._scanned_register_pages:
                    self._scanned_register_pages.append(p)
            _update_page_counter()

        def _clear_pages(x):
            self._scanned_register_pages = []
            _update_page_counter()

        btn_clear_pg.bind(on_press=_clear_pages)

        def _on_cam_click(x):
            import random
            tmp_reg = os.path.join(DATA_DIR, f'reg_page_{len(self._scanned_register_pages)+1}_{random.randint(100,999)}.jpg')
            if kivy_platform == 'win':
                select_multiple_images_cross_platform("Select Register Page(s)", _add_pages_to_list)
            else:
                # रजिस्टर के पूरे पेज के लिए सीधे कैमरा सेव (बिना 35x45 पासपोर्ट क्रॉप के)
                try:
                    from jnius import autoclass
                    from android import activity
                    PythonActivity = autoclass('org.kivy.android.PythonActivity')
                    Intent = autoclass('android.content.Intent')
                    MediaStore = autoclass('android.provider.MediaStore')
                    FileOutputStream = autoclass('java.io.FileOutputStream')
                    CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')

                    def on_reg_cam_res(request_code, result_code, intent):
                        if request_code == 9008:
                            try:
                                activity.unbind(on_activity_result=on_reg_cam_res)
                            except Exception:
                                pass
                            if result_code == -1 and intent is not None:
                                try:
                                    extras = intent.getExtras()
                                    if extras is not None and extras.get("data") is not None:
                                        bmp = extras.get("data")
                                        fos = FileOutputStream(tmp_reg)
                                        bmp.compress(CompressFormat.JPEG, 92, fos)
                                        fos.close()
                                        Clock.schedule_once(lambda dt: _add_pages_to_list([tmp_reg]), 0.1)
                                        return
                                    data_uri = intent.getData()
                                    if data_uri is not None:
                                        resolver = PythonActivity.mActivity.getContentResolver()
                                        inp = resolver.openInputStream(data_uri)
                                        with open(tmp_reg, "wb") as f_out:
                                            buf = bytearray(8192)
                                            while True:
                                                n = inp.read(buf)
                                                if n <= 0:
                                                    break
                                                f_out.write(bytes(buf[:n]))
                                        inp.close()
                                        Clock.schedule_once(lambda dt: _add_pages_to_list([tmp_reg]), 0.1)
                                except Exception as ce:
                                    print("Reg Cam Save Error:", str(ce))

                    activity.bind(on_activity_result=on_reg_cam_res)
                    cam_i = Intent(MediaStore.ACTION_IMAGE_CAPTURE)
                    PythonActivity.mActivity.startActivityForResult(cam_i, 9008)
                except Exception as err:
                    self.popup('Camera Error', str(err))

        def _on_gal_click(x):
            select_multiple_images_cross_platform("Select All Register Pages (Multiple)", _add_pages_to_list)

        btn_cam.bind(on_press=_on_cam_click)
        btn_gal.bind(on_press=_on_gal_click)

        def _run_multi_page_scan(x):
            api_key = in_api_key.text.strip()
            if not api_key:
                self.popup('API Key Required', 'Please paste your free Google Gemini API Key first!')
                return
            if not self._scanned_register_pages:
                self.popup('No Pages', 'Please capture or select at least 1 register page photo first!')
                return

            try:
                with open(api_cfg_file, 'w', encoding='utf-8') as fk:
                    fk.write(api_key)
            except Exception:
                pass

            total_pgs = len(self._scanned_register_pages)
            status_lbl.text = f'⏳ Scanning {total_pgs} register page(s)... Please wait!'
            btn_scan_now.disabled = True
            btn_cam.disabled = True
            btn_gal.disabled = True

            student_roster = []
            for sr_k, tup_v in self.attendance_fields.items():
                student_roster.append({'sr_no': str(sr_k), 'name': str(tup_v[0])})

            pages_copy = list(self._scanned_register_pages)

            def _bg_multi_ocr():
                try:
                    import base64, json, ssl, urllib.request
                    parts_list = [{
                        "text": (
                            f"You are reading {len(pages_copy)} page(s) of a school monthly attendance register for a single class. "
                            "Combine data across ALL provided pages and match each row with this student roster: "
                            f"{json.dumps(student_roster)}. "
                            "For every student found across any of the pages, count total working days (days where attendance was marked, ignoring Sundays/holidays) "
                            "and total present days (marked P, ✓, or present). "
                            "Return ONLY a valid JSON array with exact keys: "
                            "[{\"sr_no\": \"...\", \"working_days\": 24, \"presents\": 22}]. Do not include markdown or extra text."
                        )
                    }]

                    for p_img in pages_copy:
                        with open(p_img, 'rb') as f_im:
                            b64_img = base64.b64encode(f_im.read()).decode('utf-8')
                        mime_t = 'image/png' if p_img.lower().endswith('.png') else 'image/jpeg'
                        parts_list.append({"inline_data": {"mime_type": mime_t, "data": b64_img}})

                    payload = {
                        "contents": [{"parts": parts_list}],
                        "generationConfig": {"temperature": 0.1}
                    }

                    raw_text = self._call_gemini_vision_api(api_key, parts_list, timeout_sec=90)
                    parsed_list = json.loads(raw_text)

                    def _apply_counts_ui(dt):
                        updated_cnt = 0
                        for item in parsed_list:
                            s_id = str(item.get('sr_no', '')).strip().split('.')[0].strip()
                            if s_id in self.attendance_fields:
                                w_days = str(int(float(item.get('working_days', 0))))
                                p_days = str(int(float(item.get('presents', 0))))
                                tup = self.attendance_fields[s_id]
                                tup[1].text = w_days
                                tup[2].text = p_days
                                updated_cnt += 1

                        btn_scan_now.disabled = False
                        btn_cam.disabled = False
                        btn_gal.disabled = False
                        pop.dismiss()
                        self.popup('Multi-Page Scan Complete', f"✅ Scanned {total_pgs} Page(s)!\nAttendance auto-filled for {updated_cnt} students.\nPlease review and click 'SAVE ATTENDANCE RECORD'.")

                    Clock.schedule_once(_apply_counts_ui, 0)
                except Exception as ai_err:
                    err_s = str(ai_err)
                    def _err_ui(dt):
                        btn_scan_now.disabled = False
                        btn_cam.disabled = False
                        btn_gal.disabled = False
                        status_lbl.text = 'Scan failed! Check internet or API key.'
                        self.popup('Scan Error', f'Could not read register pages:\n{err_s}')
                    Clock.schedule_once(_err_ui, 0)

            import threading
            threading.Thread(target=_bg_multi_ocr, daemon=True).start()

        btn_scan_now.bind(on_press=_run_multi_page_scan)
        pop.open()

    def load_marks_entry_view(self):
        self.content_area.clear_widgets(); self.current_view = 'marks'
        is_mob = (kivy_platform != 'win')
        from kivy.uix.widget import Widget
        with self.content_area.canvas.before:
            Color(0.85, 0.95, 1.0, 1); self.c_bg = Rectangle(size=self.content_area.size, pos=self.content_area.pos)
        self.content_area.bind(size=lambda ins, val: setattr(self.c_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.c_bg, 'pos', ins.pos))
        
        lbl_mk = Label(text='STUDENT MARKS ENTRY DASHBOARD', font_size=sp(17) if is_mob else 24, bold=True, color=(0,0,0.5,1), size_hint_y=None, height=dp(36) if is_mob else 40, halign='center', valign='middle')
        lbl_mk.bind(size=lbl_mk.setter('text_size'))
        self.content_area.add_widget(lbl_mk)
        
        top_bar = GridLayout(cols=2 if is_mob else 6, size_hint_y=None, height=dp(150) if is_mob else 60, spacing=dp(8) if is_mob else 10, padding=5)
        top_bar.add_widget(Label(text='SR No:', color=(0,0,0,1), bold=True, font_size=sp(13) if is_mob else 13))
        self.marks_sr = CustomText(multiline=False, size_hint_y=None, height=dp(42) if is_mob else 36, font_size=sp(15) if is_mob else 16, only_digits=True); top_bar.add_widget(self.marks_sr)
        
        top_bar.add_widget(Label(text='Select Class:', color=(0,0,0,1), bold=True, font_size=sp(13) if is_mob else 13))
        self.class_spinner = CustomSpinner(text='Choose Class', values=('Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5'), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.class_spinner.bind(text=self.on_marks_setup_change); top_bar.add_widget(self.class_spinner)
        
        top_bar.add_widget(Label(text='Exam Type:', color=(0,0,0,1), bold=True, font_size=sp(13) if is_mob else 13))
        self.exam_spinner = CustomSpinner(text='Choose Exam', values=('Satra Pariksha 1', 'Half Yearly', 'Satra Pariksha 2', 'Annual Exam'), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.exam_spinner.bind(text=self.on_marks_setup_change); top_bar.add_widget(self.exam_spinner)
        self.content_area.add_widget(top_bar)

        # SR No. डालते ही छात्र का नाम और Active/TC स्थिति दिखाने वाली पट्टी
        self.lbl_marks_student_info = Label(
            text='Enter SR No. above to verify student name & active status',
            color=(0.05, 0.30, 0.55, 1),
            bold=True,
            font_size=sp(12.5) if is_mob else 13,
            size_hint_y=None,
            height=dp(26) if is_mob else 24,
            halign='center',
            valign='middle'
        )
        self.lbl_marks_student_info.bind(size=self.lbl_marks_student_info.setter('text_size'))
        self.content_area.add_widget(self.lbl_marks_student_info)

        def _on_marks_sr_typing(inst, val):
            sr_q = val.strip()
            if not sr_q:
                self.lbl_marks_student_info.text = 'Enter SR No. above to verify student name & active status'
                self.lbl_marks_student_info.color = (0.05, 0.30, 0.55, 1)
                return
            tc_srs = self._get_tc_issued_sr_set()
            norm_s = (sr_q.lstrip('0') or '0') if sr_q.isdigit() else sr_q.upper()
            if os.path.exists(EXCEL_FILE):
                try:
                    students_list = self._get_fast_excel_records(EXCEL_FILE)
                    for r in students_list:
                        r_sr = str(r.get('SR NO', '')).strip().split('.')[0].strip()
                        if r_sr == sr_q:
                            st_nm = str(r.get('NAME', '')).strip().upper()
                            st_cl = str(r.get('CLASS', '')).strip()
                            st_flag = str(r.get('STATUS', 'ACTIVE')).strip().upper()
                            if norm_s in tc_srs or st_flag in ['TC', 'PASSED OUT', 'PASSOUT', 'INACTIVE', 'LEFT']:
                                self.lbl_marks_student_info.text = f"{st_nm} ({st_cl}) - INACTIVE / TC ISSUED"
                                self.lbl_marks_student_info.color = (0.80, 0.10, 0.10, 1)
                            else:
                                self.lbl_marks_student_info.text = f"STUDENT: {st_nm} | {st_cl} (ACTIVE)"
                                self.lbl_marks_student_info.color = (0.02, 0.45, 0.15, 1)
                                if st_cl in self.class_spinner.values:
                                    self.class_spinner.text = st_cl
                            return

                except Exception:
                    pass
            self.lbl_marks_student_info.text = f"SR No. {sr_q} not found in Student Database"
            self.lbl_marks_student_info.color = (0.75, 0.25, 0.0, 1)

        self.marks_sr.bind(text=_on_marks_sr_typing)

        # बटन्स और नीचे के मार्क्स बॉक्स के बीच साफ़ गैप
        self.content_area.add_widget(Widget(size_hint_y=None, height=dp(10) if is_mob else 6))
        
        self.dynamic_marks_box = BoxLayout(orientation='vertical', padding=dp(5) if is_mob else 10); self.content_area.add_widget(self.dynamic_marks_box)
        
        al = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 45, spacing=10)
        self.btn_save_marks = CustomButton(text='SAVE MARKS', background_color=(0.9, 0.1, 0.1, 1), bold=True)
        self.btn_save_marks.bind(on_press=self.save_student_marks)

        self.btn_scan_marks = CustomButton(text='📷 SCAN AWARD SHEET', background_color=(0.05, 0.55, 0.25, 1), bold=True)
        self.btn_scan_marks.bind(on_press=self.open_marks_sheet_scanner_popup)

        self.btn_back_marks = CustomButton(text='BACK', background_color=(0.0, 0.0, 0.8, 1), bold=True)
        self.btn_back_marks.bind(on_press=lambda x: self.show_welcome())

        al.add_widget(self.btn_save_marks)
        al.add_widget(self.btn_scan_marks)
        al.add_widget(self.btn_back_marks)
        self.content_area.add_widget(al)

        self.marks_master_tabs = [self.marks_sr, self.class_spinner, self.exam_spinner, self.btn_save_marks, self.btn_scan_marks, self.btn_back_marks]
        self.marks_tab_index = 0
        Window.unbind(on_key_down=self.on_keyboard_down) if hasattr(self, 'on_key_down') else None
        Window.bind(on_key_down=self.on_keyboard_down)
        Clock.schedule_once(lambda dt: self.marks_master_tabs[0].set_visual_focus(True) if self.marks_master_tabs else None, 0.2)

    def on_marks_setup_change(self, spinner, text):
        cls_txt = self.class_spinner.text; ex_txt = self.exam_spinner.text
        if cls_txt == 'Choose Class' or ex_txt == 'Choose Exam': return
        is_mob = (kivy_platform != 'win')
        self.dynamic_marks_box.clear_widgets(); self.marks_fields = {}; dynamic_inputs = []
        o_max, w_max = 0, 0
        if ex_txt in ['Satra Pariksha 1', 'Satra Pariksha 2']:
            if cls_txt == 'Class 1': o_max, w_max = 10, 0
            elif cls_txt == 'Class 2': o_max, w_max = 5, 5
            else: o_max, w_max = 3, 7
        elif ex_txt == 'Half Yearly':
            if cls_txt == 'Class 1': o_max, w_max = 30, 0
            elif cls_txt == 'Class 2': o_max, w_max = 15, 15
            else: o_max, w_max = 9, 21
        elif ex_txt == 'Annual Exam':
            if cls_txt == 'Class 1': o_max, w_max = 50, 0
            elif cls_txt == 'Class 2': o_max, w_max = 25, 25
            else: o_max, w_max = 15, 35
            
        scroll = ScrollView(do_scroll_x=True, do_scroll_y=True)
        grid = GridLayout(cols=4, spacing=(dp(8), dp(10)) if is_mob else (12, 12), size_hint_y=None, padding=dp(6) if is_mob else 10)
        grid.bind(minimum_height=grid.setter('height'))
        
        hdr_h = dp(40) if is_mob else 36
        hdr_fs = sp(11.5) if is_mob else 13
        grid.add_widget(Label(text='SUBJECT', bold=True, color=(0,0,0,1), size_hint_y=None, height=hdr_h, font_size=hdr_fs))
        grid.add_widget(Label(text=f'ORAL ({o_max})', bold=True, color=(0,0,0,1), size_hint_y=None, height=hdr_h, font_size=hdr_fs))
        grid.add_widget(Label(text=f'WRIT ({w_max})', bold=True, color=(0,0,0,1), size_hint_y=None, height=hdr_h, font_size=hdr_fs))
        grid.add_widget(Label(text='TOTAL', bold=True, color=(0,0,0,1), size_hint_y=None, height=hdr_h, font_size=hdr_fs))
        
        subjects = ['Hindi', 'English', 'Maths'] if cls_txt in ['Class 1', 'Class 2'] else ['Hindi', 'English', 'Maths', 'EVS', 'Sanskrit', 'Art', 'Naitik Shiksha']
        row_h = dp(44) if is_mob else 36
        for sub in subjects:
            lbl_s = Label(text=sub, color=(0,0.2,0.4,1), bold=True, size_hint_y=None, height=row_h, font_size=sp(12.5) if is_mob else 13, halign='left', valign='middle')
            lbl_s.bind(size=lbl_s.setter('text_size'))
            grid.add_widget(lbl_s)
            
            oral_in = CustomText(multiline=False, text='0', size_hint_y=None, height=row_h, halign='center')
            writ_in = CustomText(multiline=False, text='0', size_hint_y=None, height=row_h, halign='center')
            total_box = TextInput(multiline=False, text='0', readonly=True, background_color=(0.90, 0.98, 0.92, 1), halign='center', size_hint_y=None, height=row_h, font_size=sp(14) if is_mob else 14)
            
            def update_total(instance, value, o=oral_in, w=writ_in, t=total_box):
                try: t.text = str(int((float(o.text) if o.text.strip() else 0)+(float(w.text) if w.text.strip() and w.text!='N/A' else 0)))
                except: t.text = '0'
            oral_in.bind(text=update_total); dynamic_inputs.append(oral_in)
            if cls_txt == 'Class 1': writ_in.text = 'N/A'; writ_in.disabled = True; writ_in.background_color = (0.85, 0.85, 0.85, 1)
            else: writ_in.bind(text=update_total); dynamic_inputs.append(writ_in)
            grid.add_widget(oral_in); grid.add_widget(writ_in); grid.add_widget(total_box); self.marks_fields[f"{sub}_Oral"] = oral_in; self.marks_fields[f"{sub}_Written"] = writ_in
        scroll.add_widget(grid); self.dynamic_marks_box.add_widget(scroll)
        self.marks_master_tabs = [self.marks_sr, self.class_spinner, self.exam_spinner] + dynamic_inputs + [self.btn_save_marks, self.btn_back_marks]
        try: self.marks_tab_index = self.marks_master_tabs.index(spinner)
        except: self.marks_tab_index = 0

    def save_student_marks(self, instance):
        sr_txt = self.marks_sr.text.strip()
        cls_txt = self.class_spinner.text.strip()
        ex_txt = self.exam_spinner.text.strip()
        if not sr_txt or cls_txt == 'Choose Class' or ex_txt == 'Choose Exam':
            self.popup('Alert', 'Please enter SR No, Class, and Exam Type!')
            return

        # जांचें कि छात्र सक्रिय (Active) है या TC कट चुकी है
        tc_srs = self._get_tc_issued_sr_set()
        norm_sr = (sr_txt.lstrip('0') or '0') if sr_txt.isdigit() else sr_txt.upper()
        if norm_sr in tc_srs:
            self.popup('Inactive Student', f'SR No. {sr_txt} has already been issued a Transfer Certificate (TC)!')
            return

        marks_row = {'SR No': sr_txt, 'Class': cls_txt, 'Exam Type': ex_txt}
        for k, v in self.marks_fields.items():
            marks_row[k] = v.text.strip()

        try:
            new_df = pd.DataFrame([marks_row])
            if not os.path.exists(MARKS_FILE):
                new_df.to_excel(MARKS_FILE, index=False)
            else:
                old_df = pd.read_excel(MARKS_FILE, dtype=str)
                kept_rows = []
                for _, r_old in old_df.iterrows():
                    o_sr = str(r_old.get('SR No', '')).strip().split('.')[0].strip()
                    o_cl = str(r_old.get('Class', '')).strip().lower()
                    o_ex = str(r_old.get('Exam Type', '')).strip().lower()
                    if not (o_sr == sr_txt and o_cl == cls_txt.lower() and o_ex == ex_txt.lower()):
                        kept_rows.append(dict(r_old))
                cleaned_old = pd.DataFrame(kept_rows, columns=old_df.columns)
                pd.concat([cleaned_old, new_df], ignore_index=True).to_excel(MARKS_FILE, index=False)

            self.popup('Success', f'SR No. {sr_txt} ({ex_txt}) marks saved successfully!')
            self.load_marks_entry_view()
        except Exception as e:
            self.popup('Error', str(e))
    
    # 📝 📷 [AI MARKS AWARD SHEET SCANNER]: अंक पंजिका के फोटो से पूरी क्लास के अंक सीधे सेव करना
    def open_marks_sheet_scanner_popup(self, instance=None):
        cls_txt = self.class_spinner.text.strip()
        ex_txt = self.exam_spinner.text.strip()
        if cls_txt == 'Choose Class' or ex_txt == 'Choose Exam':
            self.popup('Select First', 'Please select Class and Exam Type above before scanning!')
            return

        is_mob = (kivy_platform != 'win')
        api_cfg_file = os.path.join(DATA_DIR, 'Gemini_API_Config.txt')
        saved_key = ''
        if os.path.exists(api_cfg_file):
            try:
                with open(api_cfg_file, 'r', encoding='utf-8') as fk:
                    saved_key = fk.read().strip()
            except Exception:
                pass

        self._scanned_marks_pages = []
        pl = BoxLayout(orientation='vertical', padding=dp(14) if is_mob else 18, spacing=dp(9))
        lbl_i = Label(text=f'Scanning Award Sheet for {cls_txt} ({ex_txt}):\nAdd 1 or more photos of Marks Register to auto-save all students marks.', color=(1, 1, 1, 1), font_size=sp(12.5), size_hint_y=None, height=dp(44), halign='left')
        lbl_i.bind(size=lbl_i.setter('text_size'))
        pl.add_widget(lbl_i)

        in_key = CustomText(text=saved_key, hint_text='Paste Gemini API Key', password=True, multiline=False, size_hint_y=None, height=dp(42))
        pl.add_widget(in_key)

        row_add = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
        btn_cam = Button(text='📷 + CAMERA PAGE', background_normal='', background_color=(0.08, 0.42, 0.78, 1), bold=True, font_size=sp(12))
        btn_gal = Button(text='🖼️ + GALLERY PAGES', background_normal='', background_color=(0.25, 0.35, 0.45, 1), bold=True, font_size=sp(12))
        row_add.add_widget(btn_cam); row_add.add_widget(btn_gal)
        pl.add_widget(row_add)

        st_lbl = Label(text='Pages Selected: 0', color=(1, 1, 0.6, 1), bold=True, font_size=sp(13), size_hint_y=None, height=dp(26))
        pl.add_widget(st_lbl)

        row_act = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
        btn_go = Button(text='🚀 SCAN & SAVE ALL MARKS', background_normal='', background_color=(0.05, 0.58, 0.25, 1), bold=True, font_size=sp(12))
        btn_cls = Button(text='CLOSE', size_hint_x=0.35, background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12))
        row_act.add_widget(btn_go); row_act.add_widget(btn_cls)
        pl.add_widget(row_act)

        pop = Popup(title='Smart Marks Award Sheet Scanner', content=pl, size_hint=(0.94, 0.62) if is_mob else (0.54, 0.50), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        btn_cls.bind(on_press=pop.dismiss)

        def _add_mk_pgs(plist):
            if isinstance(plist, str): plist = [plist]
            for p in plist:
                if p and os.path.exists(p) and p not in self._scanned_marks_pages:
                    self._scanned_marks_pages.append(p)
            st_lbl.text = f'Pages Added: {len(self._scanned_marks_pages)}'

        def _capture_marks_cam_page(x):
            import random
            tmp_mk = os.path.join(DATA_DIR, f'marks_scan_{len(self._scanned_marks_pages)+1}_{random.randint(100,999)}.jpg')
            if kivy_platform == 'win':
                try:
                    import cv2
                    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                    ret, frame = cap.read()
                    cap.release()
                    if ret:
                        cv2.imwrite(tmp_mk, frame)
                        _add_mk_pgs([tmp_mk])
                    else:
                        select_multiple_images_cross_platform("Select Marks Register Pages", _add_mk_pgs)
                except Exception:
                    select_multiple_images_cross_platform("Select Marks Register Pages", _add_mk_pgs)
            else:
                try:
                    from jnius import autoclass
                    from android import activity
                    PythonActivity = autoclass('org.kivy.android.PythonActivity')
                    Intent = autoclass('android.content.Intent')
                    MediaStore = autoclass('android.provider.MediaStore')
                    FileOutputStream = autoclass('java.io.FileOutputStream')
                    CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')

                    def _on_mk_cam_res(req_c, res_c, intent):
                        if req_c == 9019:
                            try:
                                activity.unbind(on_activity_result=_on_mk_cam_res)
                            except Exception:
                                pass
                            if res_c == -1 and intent is not None:
                                try:
                                    ext_b = intent.getExtras()
                                    if ext_b is not None and ext_b.get("data") is not None:
                                        fos = FileOutputStream(tmp_mk)
                                        ext_b.get("data").compress(CompressFormat.JPEG, 92, fos)
                                        fos.close()
                                        Clock.schedule_once(lambda dt: _add_mk_pgs([tmp_mk]), 0.1)
                                        return
                                    d_uri = intent.getData()
                                    if d_uri is not None:
                                        res_obj = PythonActivity.mActivity.getContentResolver()
                                        inp = res_obj.openInputStream(d_uri)
                                        with open(tmp_mk, "wb") as fo:
                                            buf = bytearray(8192)
                                            while True:
                                                n = inp.read(buf)
                                                if n <= 0:
                                                    break
                                                fo.write(bytes(buf[:n]))
                                        inp.close()
                                        Clock.schedule_once(lambda dt: _add_mk_pgs([tmp_mk]), 0.1)
                                except Exception as cam_e:
                                    print("Marks Cam Save Error:", str(cam_e))

                    activity.bind(on_activity_result=_on_mk_cam_res)
                    PythonActivity.mActivity.startActivityForResult(Intent(MediaStore.ACTION_IMAGE_CAPTURE), 9019)
                except Exception as err:
                    self.popup('Camera Error', str(err))

        btn_cam.bind(on_press=_capture_marks_cam_page)

        btn_gal.bind(on_press=lambda x: select_multiple_images_cross_platform("Select Marks Register Pages", _add_mk_pgs))

        def _scan_marks_now(x):
            api_key = in_key.text.strip()
            if not api_key or not self._scanned_marks_pages:
                self.popup('Alert', 'Please enter API Key and select at least 1 Marks Sheet photo!'); return
            try:
                with open(api_cfg_file, 'w', encoding='utf-8') as fk: fk.write(api_key)
            except Exception: pass

            st_lbl.text = '⏳ Reading Marks Sheet... Please wait!'
            btn_go.disabled = True
            pages_cp = list(self._scanned_marks_pages)

            # कक्षा के सक्रिय छात्रों की सूची निकालें
            roster = []
            if os.path.exists(EXCEL_FILE):
                all_st = self._get_fast_excel_records(EXCEL_FILE)
                tc_srs = self._get_tc_issued_sr_set()
                for r in all_st:
                    if str(r.get('CLASS', '')).strip().lower() == cls_txt.lower():
                        sr_c = str(r.get('SR NO', '')).split('.')[0].strip()
                        if sr_c and (sr_c.lstrip('0') or '0') not in tc_srs:
                            roster.append({'sr_no': sr_c, 'name': str(r.get('NAME', '')).strip()})

            subjects = ['Hindi', 'English', 'Maths'] if cls_txt in ['Class 1', 'Class 2'] else ['Hindi', 'English', 'Maths', 'EVS', 'Sanskrit', 'Art', 'Naitik Shiksha']

            def _bg_marks():
                try:
                    import base64, json, ssl, urllib.request
                    parts = [{"text": (
                        f"You are reading a school exam marks award sheet for {cls_txt} ({ex_txt}). "
                        f"Match students with this roster: {json.dumps(roster)}. "
                        f"Extract Oral and Written marks for subjects: {json.dumps(subjects)}. "
                        "If only total marks per subject are written, put total in Written and 0 in Oral (except Class 1 where all go in Oral). "
                        "Return ONLY a valid JSON array: [{\"sr_no\": \"101\", \"marks\": {\"Hindi_Oral\": 8, \"Hindi_Written\": 20}}]."
                    )}]
                    for p_im in pages_cp:
                        with open(p_im, 'rb') as fi:
                            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(fi.read()).decode('utf-8')}})

                    raw_t = self._call_gemini_vision_api(api_key, parts, timeout_sec=90)
                    parsed_students = json.loads(raw_t)

                    def _save_bulk_marks_ui(dt):
                        new_rows = []
                        scanned_srs = set()
                        for item in parsed_students:
                            sr_v = str(item.get('sr_no', '')).strip().split('.')[0].strip()
                            if not sr_v: continue
                            scanned_srs.add(sr_v)
                            row_d = {'SR No': sr_v, 'Class': cls_txt, 'Exam Type': ex_txt}
                            m_dict = item.get('marks', {})
                            for sub in subjects:
                                row_d[f"{sub}_Oral"] = str(m_dict.get(f"{sub}_Oral", 0))
                                row_d[f"{sub}_Written"] = 'N/A' if cls_txt == 'Class 1' else str(m_dict.get(f"{sub}_Written", 0))
                            new_rows.append(row_d)

                        if new_rows:
                            df_new = pd.DataFrame(new_rows)
                            if not os.path.exists(MARKS_FILE):
                                df_new.to_excel(MARKS_FILE, index=False)
                            else:
                                df_old = pd.read_excel(MARKS_FILE, dtype=str)
                                kept = []
                                for _, ro in df_old.iterrows():
                                    o_sr = str(ro.get('SR No', '')).split('.')[0].strip()
                                    o_cl = str(ro.get('Class', '')).strip().lower()
                                    o_ex = str(ro.get('Exam Type', '')).strip().lower()
                                    if not (o_sr in scanned_srs and o_cl == cls_txt.lower() and o_ex == ex_txt.lower()):
                                        kept.append(dict(ro))
                                pd.concat([pd.DataFrame(kept, columns=df_old.columns), df_new], ignore_index=True).to_excel(MARKS_FILE, index=False)

                        btn_go.disabled = False
                        pop.dismiss()
                        self.popup('Marks Scan Complete', f"✅ {len(new_rows)} Students' Marks ({ex_txt}) auto-saved to Marks Database!")
                    Clock.schedule_once(_save_bulk_marks_ui, 0)
                except Exception as ex:
                    err_m = str(ex)
                    Clock.schedule_once(lambda dt: [setattr(btn_go, 'disabled', False), self.popup('Scan Error', err_m)], 0)
                finally:
                    self._cleanup_temp_scan_images(pages_cp)

            import threading
            threading.Thread(target=_bg_marks, daemon=True).start()

        btn_go.bind(on_press=_scan_marks_now)
        pop.open()

    # 🍱 [भाग 1]: मुख्य एमडीएम व्यू लॉन्चर (मोबाइल Portrait स्क्रॉल बार सहित)
    def load_mdm_view(self):
        self.content_area.clear_widgets(); self.current_view = 'mdm'; self.mdm_fields = {}
        is_mob = (kivy_platform != 'win')
        with self.content_area.canvas.before:
            Color(0.95, 0.94, 0.91, 1); self.c_bg = Rectangle(size=self.content_area.size, pos=self.content_area.pos)
        self.content_area.bind(size=lambda ins, val: setattr(self.c_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.c_bg, 'pos', ins.pos))
        
        top_bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 45, spacing=dp(8) if is_mob else 10, padding=4)
        if is_mob:
            top_bar.size_hint_x = None
            top_bar.bind(minimum_width=top_bar.setter('width'))

        self.btn_daily_food = Button(text='🍱 OPTION 1: DAILY FOOD', background_color=(0.1, 0.45, 0.3, 1), bold=True, font_size=sp(12.5) if is_mob else 13.5, size_hint_x=None if is_mob else 1, width=dp(185))
        self.btn_bank_ledger = Button(text='💰 OPTION 2: BANK LEDGER', background_color=(0.6, 0.35, 0.05, 1), bold=True, font_size=sp(12.5) if is_mob else 13.5, size_hint_x=None if is_mob else 1, width=dp(195))
        self.btn_ration_stock = Button(text='🌾 OPTION 3: RATION STOCK', background_color=(0.1, 0.4, 0.6, 1), bold=True, font_size=sp(12.5) if is_mob else 13.5, size_hint_x=None if is_mob else 1, width=dp(195))
        
        self.btn_daily_food.bind(on_press=lambda x: self.switch_mdm_sub_view('daily'))
        self.btn_bank_ledger.bind(on_press=lambda x: self.switch_mdm_sub_view('ledger'))
        self.btn_ration_stock.bind(on_press=lambda x: self.switch_mdm_sub_view('ration'))
        
        top_bar.add_widget(self.btn_daily_food); top_bar.add_widget(self.btn_bank_ledger); top_bar.add_widget(self.btn_ration_stock)
        if is_mob:
            top_scroll = ScrollView(size_hint=(1, None), height=dp(52), do_scroll_x=True, do_scroll_y=False)
            top_scroll.add_widget(top_bar)
            self.content_area.add_widget(top_scroll)
        else:
            self.content_area.add_widget(top_bar)
        
        self.mdm_sub_box = BoxLayout(orientation='vertical', padding=5)
        self.content_area.add_widget(self.mdm_sub_box)
        self.switch_mdm_sub_view('daily')

    def switch_mdm_sub_view(self, view_type):
        self.current_mdm_sub_view_type = str(view_type).strip().lower()
        self.mdm_sub_box.clear_widgets()
        is_mob = (kivy_platform != 'win')
        
        if view_type == 'daily':
            ctrl_bar = GridLayout(cols=2 if is_mob else 7, size_hint_y=None, height=dp(190) if is_mob else 46, spacing=dp(8) if is_mob else 8, padding=4)
            ctrl_bar.add_widget(Label(text='Select Month:', color=(0,0,0,1), bold=True, font_size=sp(12.5) if is_mob else 12))
            self.mdm_month_spinner = CustomSpinner(text='November', values=('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'), size_hint_y=None, height=dp(42) if is_mob else 36)
            self.mdm_month_spinner.bind(text=lambda sp, tx: [setattr(self, 'mdm_popup_focus_index', 3), self.refresh_mdm_grid()]); ctrl_bar.add_widget(self.mdm_month_spinner)
            
            ctrl_bar.add_widget(Label(text='Select Year:', color=(0,0,0,1), bold=True, font_size=sp(12.5) if is_mob else 12))
            self.mdm_year_spinner = CustomSpinner(text='2026', values=[str(x) for x in range(2020, 2036)], size_hint_y=None, height=dp(42) if is_mob else 36)
            self.mdm_year_spinner.bind(text=lambda sp, tx: [setattr(self, 'mdm_popup_focus_index', 4), self.refresh_mdm_grid()]); ctrl_bar.add_widget(self.mdm_year_spinner)
            
            self.btn_scan_mdm = Button(text='📷 SCAN MDM', background_normal='', background_color=(0.05, 0.55, 0.25, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
            self.btn_scan_mdm.bind(on_press=self.open_mdm_register_scanner_popup)
            ctrl_bar.add_widget(self.btn_scan_mdm)

            self.btn_print_m_food = Button(text='🖨️ PRINT MPR', background_normal='', background_color=(0.85, 0.45, 0.0, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
            self.btn_print_m_food.bind(on_press=lambda x: self.generate_mdm_monthly_mpr_pdf())
            ctrl_bar.add_widget(self.btn_print_m_food)

            self.btn_brc_report = Button(text='📋 BRC REPORT', background_normal='', background_color=(0.08, 0.42, 0.78, 1), bold=True, font_size=sp(12) if is_mob else 11, size_hint_y=None, height=dp(42) if is_mob else 36)
            self.btn_brc_report.bind(on_press=lambda x: self.open_brc_mdm_report_preview_popup())
            ctrl_bar.add_widget(self.btn_brc_report)

            self.mdm_sub_box.add_widget(ctrl_bar)

            # 💱 चारों MDM दरों (Conversion, Fruit, Meetha Halwa, Namkeen Halwa) को बदलने की पट्टी
            curr_rates = self._get_mdm_all_rates()
            rates_bar = GridLayout(cols=4 if is_mob else 8, size_hint_y=None, height=dp(84) if is_mob else 38, spacing=dp(6) if is_mob else 8, padding=(5, 2))

            rates_bar.add_widget(Label(text='Conv (₹):', color=(0.55, 0.05, 0.05, 1), bold=True, font_size=sp(12) if is_mob else 11.5))
            self.mdm_conv_rate_input = CustomText(text=f"{curr_rates['conv']:.2f}", multiline=False, halign='center', size_hint_y=None, height=dp(36) if is_mob else 32)
            rates_bar.add_widget(self.mdm_conv_rate_input)

            rates_bar.add_widget(Label(text='Fruit (₹):', color=(0.05, 0.45, 0.15, 1), bold=True, font_size=sp(12) if is_mob else 11.5))
            self.mdm_fruit_rate_input = CustomText(text=f"{curr_rates['fruit']:.2f}", multiline=False, halign='center', size_hint_y=None, height=dp(36) if is_mob else 32)
            rates_bar.add_widget(self.mdm_fruit_rate_input)

            rates_bar.add_widget(Label(text='Meetha (₹):', color=(0.55, 0.25, 0.0, 1), bold=True, font_size=sp(12) if is_mob else 11.5))
            self.mdm_meetha_rate_input = CustomText(text=f"{curr_rates['meetha']:.2f}", multiline=False, halign='center', size_hint_y=None, height=dp(36) if is_mob else 32)
            rates_bar.add_widget(self.mdm_meetha_rate_input)

            rates_bar.add_widget(Label(text='Namkeen (₹):', color=(0.08, 0.35, 0.65, 1), bold=True, font_size=sp(12) if is_mob else 11.5))
            self.mdm_namkeen_rate_input = CustomText(text=f"{curr_rates['namkeen']:.2f}", multiline=False, halign='center', size_hint_y=None, height=dp(36) if is_mob else 32)
            rates_bar.add_widget(self.mdm_namkeen_rate_input)

            def _on_any_rate_changed(ins, val):
                try:
                    c_v = float(self.mdm_conv_rate_input.text.strip() or 0)
                    f_v = float(self.mdm_fruit_rate_input.text.strip() or 0)
                    m_v = float(self.mdm_meetha_rate_input.text.strip() or 0)
                    n_v = float(self.mdm_namkeen_rate_input.text.strip() or 0)
                    if c_v > 0 and f_v > 0 and m_v > 0 and n_v > 0:
                        self._save_mdm_all_rates({'conv': c_v, 'fruit': f_v, 'meetha': m_v, 'namkeen': n_v})
                        if ins == self.mdm_conv_rate_input:
                            self.refresh_mdm_grid()
                except Exception:
                    pass

            for r_inp in (self.mdm_conv_rate_input, self.mdm_fruit_rate_input, self.mdm_meetha_rate_input, self.mdm_namkeen_rate_input):
                r_inp.bind(text=_on_any_rate_changed)

            self.mdm_sub_box.add_widget(rates_bar)
            self.mdm_grid_box = BoxLayout(orientation='vertical', padding=5); self.mdm_sub_box.add_widget(self.mdm_grid_box)
            
            al = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 45, spacing=10)
            self.btn_save_mdm = CustomButton(text='LOCK & SAVE MDM', background_color=(0.02, 0.45, 0.2, 1), bold=True)
            self.btn_save_mdm.bind(on_press=self.save_mdm_data)
            self.btn_back_mdm = CustomButton(text='BACK', background_color=(0.7, 0.1, 0.1, 1), bold=True)
            self.btn_back_mdm.bind(on_press=lambda x: self.show_welcome())
            al.add_widget(self.btn_save_mdm); al.add_widget(self.btn_back_mdm)
            self.mdm_sub_box.add_widget(al)
            
            self.refresh_mdm_grid()
  
        elif view_type == 'ledger':
            self.load_mdm_financial_ledger_ui()
            for child in self.mdm_sub_box.children:
                if isinstance(child, BoxLayout) and len(child.children) == 3:
                    self.btn_print_m_ledg = child.children[2]
                    self.btn_print_a_ledg = child.children[1]
                    self.btn_save_tx = child.children[0]
            
        elif view_type == 'ration':
            self.load_mdm_ration_stock_ui()
            for child in self.mdm_sub_box.children:
                if isinstance(child, BoxLayout) and len(child.children) == 1:
                    self.btn_save_rat = child.children[0]
        # ====================================================================
        mdm_all_controls_chain = []
        
        # 1️⃣ सबसे पहले टॉप नेविगेशन बार के ३ मुख्य ऑप्शन्स हुक
        if hasattr(self, 'btn_daily_food') and self.btn_daily_food: mdm_all_controls_chain.append(self.btn_daily_food)
        if hasattr(self, 'btn_bank_ledger') and self.btn_bank_ledger: mdm_all_controls_chain.append(self.btn_bank_ledger)
        if hasattr(self, 'btn_ration_stock') and self.btn_ration_stock: mdm_all_controls_chain.append(self.btn_ration_stock)
        
        # 🔷 केस ए: यदि दैनिक भोजन वितरण (Option 1) सक्रिय है
        if self.current_mdm_sub_view_type == 'daily':
            if hasattr(self, 'mdm_month_spinner'): mdm_all_controls_chain.append(self.mdm_month_spinner)
            if hasattr(self, 'mdm_year_spinner'): mdm_all_controls_chain.append(self.mdm_year_spinner)
            if hasattr(self, 'btn_print_m_food'): mdm_all_controls_chain.append(self.btn_print_m_food)
            if hasattr(self, 'mdm_seq') and self.mdm_seq:
                # डुप्लीकेट क्लीनर फ़िल्टर
                for item_w in self.mdm_seq:
                    if item_w not in mdm_all_controls_chain and item_w != getattr(self,'btn_save_mdm',None) and item_w != getattr(self,'btn_back_mdm',None):
                        mdm_all_controls_chain.append(item_w)
            if hasattr(self, 'btn_save_mdm'): mdm_all_controls_chain.append(self.btn_save_mdm)
            if hasattr(self, 'btn_back_mdm'): mdm_all_controls_chain.append(self.btn_back_mdm)
            
        # 🔷 केस बी: यदि बैंक पासबुक वित्तीय लेज़र (Option 2) सक्रिय है
        elif self.current_mdm_sub_view_type == 'ledger':
            if hasattr(self, 'f_tx_type') and self.f_tx_type: mdm_all_controls_chain.append(self.f_tx_type)
            if hasattr(self, 'f_rec_date') and self.f_rec_date: mdm_all_controls_chain.append(self.f_rec_date)
            if hasattr(self, 'f_open_bal') and self.f_open_bal: mdm_all_controls_chain.append(self.f_open_bal)
            if hasattr(self, 'f_rec_amt') and self.f_rec_amt: mdm_all_controls_chain.append(self.f_rec_amt)
            if hasattr(self, 'f_exp_date') and self.f_exp_date: mdm_all_controls_chain.append(self.f_exp_date)
            if hasattr(self, 'f_exp_amt') and self.f_exp_amt: mdm_all_controls_chain.append(self.f_exp_amt)
            if hasattr(self, 'f_cheque') and self.f_cheque: mdm_all_controls_chain.append(self.f_cheque)
            if hasattr(self, 'btn_print_m_ledg') and self.btn_print_m_ledg: mdm_all_controls_chain.append(self.btn_print_m_ledg)
            if hasattr(self, 'btn_print_a_ledg') and self.btn_print_a_ledg: mdm_all_controls_chain.append(self.btn_print_a_ledg)
            if hasattr(self, 'btn_save_tx') and self.btn_save_tx: mdm_all_controls_chain.append(self.btn_save_tx)
            
        # 🔷 केस सी: यदि राशन स्टॉक बहीखाता (Option 3) सक्रिय है
        elif self.current_mdm_sub_view_type == 'ration':
            if hasattr(self, 'r_month') and self.r_month: mdm_all_controls_chain.append(self.r_month)
            if hasattr(self, 'r_year') and self.r_year: mdm_all_controls_chain.append(self.r_year)
            if hasattr(self, 'r_op_wheat') and self.r_op_wheat: mdm_all_controls_chain.append(self.r_op_wheat)
            if hasattr(self, 'r_op_rice') and self.r_op_rice: mdm_all_controls_chain.append(self.r_op_rice)
            if hasattr(self, 'r_rec_wheat') and self.r_rec_wheat: mdm_all_controls_chain.append(self.r_rec_wheat)
            if hasattr(self, 'r_rec_rice') and self.r_rec_rice: mdm_all_controls_chain.append(self.r_rec_rice)
            if hasattr(self, 'r_con_wheat') and self.r_con_wheat: mdm_all_controls_chain.append(self.r_con_wheat)
            if hasattr(self, 'r_con_rice') and self.r_con_rice: mdm_all_controls_chain.append(self.r_con_rice)
            if hasattr(self, 'btn_save_rat') and self.btn_save_rat: mdm_all_controls_chain.append(self.btn_save_rat)

                    # 👑 [डायनामिक फ़ोकस मेन्टेन पैच]: स्पिनर बदलने पर कर्सर को पीछे भागने से रोकने का शत-प्रतिशत अचूक फिक्स
        self.mdm_seq = mdm_all_controls_chain
        
        # वर्तमान खुले विजेट को ढूंढना कि पहले कर्सर कहाँ था
        old_focused_text = ""
        if hasattr(self, 'current_mdm_focused_widget_type'):
            old_focused_text = self.current_mdm_focused_widget_type
            
        # डिफ़ॉल्ट रूप से शुरुआत 0
        target_restore_idx = 0
        
        # यदि यूज़र ने महीना बदला था, तो कर्सर को वापस महीना (Index 3) या साल (Index 4) पर ही रोक कर रखना
        for idx, w in enumerate(self.mdm_seq):
            if old_focused_text == "month" and ('Spinner' in str(type(w)) or 'CustomSpinner' in str(type(w))) and getattr(w, 'values', []) and 'January' in str(w.values):
                target_restore_idx = idx; break
            elif old_focused_text == "year" and ('Spinner' in str(type(w)) or 'CustomSpinner' in str(type(w))) and getattr(w, 'values', []) and '2026' in str(w.values):
                target_restore_idx = idx; break
                
                # ✨ [अल्टीमेट री-डायरेक्टर बाईपास पैच]: मान बदलने पर यह इंडेक्स को स्थिर रखेगा जिससे लगातार महीने बदलेंगे!
        if hasattr(self, 'mdm_popup_focus_index') and self.mdm_popup_focus_index is not None:
            if self.mdm_popup_focus_index >= len(self.mdm_seq):
                self.mdm_popup_focus_index = 3 if self.current_mdm_focused_widget_type == "month" else (4 if self.current_mdm_focused_widget_type == "year" else 0)
        else:
            self.mdm_popup_focus_index = 0

        def update_mdm_global_view_colors():
            for w in self.mdm_seq:
                if hasattr(w, 'background_color'): w.background_color = (1, 1, 1, 1)
                if hasattr(w, 'set_visual_focus'): w.set_visual_focus(False)
                elif hasattr(w, 'state'): w.state = 'normal'
                if ('Spinner' in str(type(w)) or 'CustomSpinner' in str(type(w))) and hasattr(w, 'dismiss'):
                    w.dismiss(); w.is_open = False
                    
            if self.mdm_popup_focus_index < len(self.mdm_seq):
                target_w = self.mdm_seq[self.mdm_popup_focus_index]
                target_type = str(type(target_w))
                if hasattr(target_w, 'set_visual_focus'): target_w.set_visual_focus(True)
                if 'CustomText' in target_type or 'TextInput' in target_type:
                    target_w.background_color = (0.9, 1.0, 0.9, 1); target_w.focus = True
                elif 'Button' in target_type or 'CustomButton' in target_type: target_w.state = 'down'

        def mdm_universal_keyboard_hook(window_instance, key, scancode, codepoint, modifiers):
            if self.current_view != 'mdm': return False
            num_w = len(self.mdm_seq)
            current_w = self.mdm_seq[self.mdm_popup_focus_index] if self.mdm_popup_focus_index < num_w else None
            
            if key in (273, 274, 275, 276):
                if current_w and ('CustomSpinner' in str(type(current_w)) or 'Spinner' in str(type(current_w))):
                    vals = current_w.values
                    s_idx = vals.index(current_w.text) if current_w.text in vals else -1
                    shift_val = -1 if key in (273, 276) else 1
                    current_w.text = vals[(s_idx + shift_val) % len(vals)]; return True
                shift = -1 if key in (273, 276) else 1
                self.mdm_popup_focus_index = (self.mdm_popup_focus_index + shift) % num_w
                update_mdm_global_view_colors(); return True
                
            elif key in (9, 13, 271):
                if key in (13, 271) and current_w:
                    btn_txt = getattr(current_w, 'text', '').upper()
                    if 'OPTION 1' in btn_txt: 
                        self.switch_mdm_sub_view('daily'); return True
                    elif 'OPTION 2' in btn_txt: 
                        self.switch_mdm_sub_view('ledger'); return True
                    elif 'OPTION 3' in btn_txt: 
                        self.switch_mdm_sub_view('ration'); return True
                
                if current_w and ('Button' in str(type(current_w)) or 'CustomButton' in str(type(current_w))):
                    current_w.state = 'normal'
                    if key in (13, 271): 
                        current_w.trigger_action(); return True
                
                shift = -1 if 'shift' in modifiers else 1
                self.mdm_popup_focus_index = (self.mdm_popup_focus_index + shift) % num_w
                update_mdm_global_view_colors(); return True
            return False

        from kivy.core.window import Window
        Window.bind(on_key_down=mdm_universal_keyboard_hook)
        from kivy.clock import Clock
        Clock.schedule_once(lambda dt: update_mdm_global_view_colors(), 0.05)

    def _is_nutrient_halwa_period(self, y_val, m_num, day_num):
        if (y_val == 2026 and m_num in (11, 12)) or (y_val == 2027 and m_num == 1):
            return True
        if y_val == 2027 and m_num == 2 and day_num <= 21:
            return True
        return False

    def _get_mdm_all_rates(self):
        import json
        rates = {'conv': 6.78, 'fruit': 4.00, 'meetha': 7.00, 'namkeen': 4.00}
        cfg_json = os.path.join(DATA_DIR, 'MDM_Rates_Config.json')
        if os.path.exists(cfg_json):
            try:
                with open(cfg_json, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                for k in rates:
                    if float(saved.get(k, 0)) > 0:
                        rates[k] = float(saved[k])
                return rates
            except Exception:
                pass
        # पुराने सिंगल रेट फाइल का बैकअप समर्थन
        old_cfg = os.path.join(DATA_DIR, 'MDM_Rate_Config.txt')
        if os.path.exists(old_cfg):
            try:
                v = float(open(old_cfg, 'r', encoding='utf-8').read().strip())
                if v > 0:
                    rates['conv'] = v
            except Exception:
                pass
        return rates

    def _save_mdm_all_rates(self, new_rates_dict):
        import json
        try:
            with open(os.path.join(DATA_DIR, 'MDM_Rates_Config.json'), 'w', encoding='utf-8') as f:
                json.dump(new_rates_dict, f)
        except Exception:
            pass

    def _get_mdm_conversion_rate(self):
        return self._get_mdm_all_rates()['conv']

    def _get_friday_halwa_info(self, day_num):
        rts = self._get_mdm_all_rates()
        fri_nth = ((day_num - 1) // 7) + 1
        if fri_nth in (1, 3):
            return "Meetha Halwa", rts['meetha']
        elif fri_nth in (2, 4):
            return "Namkeen Halwa", rts['namkeen']
        return "Meetha Halwa", rts['meetha']

    def refresh_mdm_grid(self):
        self.mdm_grid_box.clear_widgets(); self.mdm_fields = {}; dynamic_inputs = []
        is_mob = (kivy_platform != 'win')
        m_name = self.mdm_month_spinner.text.strip(); y_val = int(self.mdm_year_spinner.text)
        current_period = f"{m_name}-{y_val}".replace(' ', '').lower()

        months_days = {'January':31, 'February':29 if (y_val%4==0 and (y_val%100!=0 or y_val%400==0)) else 28, 'March':31, 'April':30, 'May':31, 'June':30, 'July':31, 'August':31, 'September':30, 'October':31, 'November':30, 'December':31}
        total_days = months_days.get(m_name, 31)
        months_num = {'January':1, 'February':2, 'March':3, 'April':4, 'May':5, 'June':6, 'July':7, 'August':8, 'September':9, 'October':10, 'November':11, 'December':12}
        m_num = months_num[m_name]

        saved_day_map = {}
        mdm_db_path = os.path.join(DATA_DIR, 'MDM_Database.xlsx') if os.path.exists(os.path.join(DATA_DIR, 'MDM_Database.xlsx')) else 'MDM_Database.xlsx'
        if os.path.exists(mdm_db_path):
            try:
                df_ex = pd.read_excel(mdm_db_path, dtype=str)
                for _, rx in df_ex.iterrows():
                    if str(rx.get('Month-Year', '')).strip().replace(' ', '').lower() == current_period:
                        dk = str(rx.get('Date', '')).strip().split('.')[0].strip()
                        if not dk:
                            continue
                        new_tp = int(float(str(rx.get('Total Present', 0)).strip() or 0))
                        if dk in saved_day_map:
                            old_tp = int(float(str(saved_day_map[dk].get('Total Present', 0)).strip() or 0))
                            if old_tp > 0 and new_tp == 0:
                                continue
                        saved_day_map[dk] = dict(rx)
            except Exception:
                pass

        scroll = ScrollView(do_scroll_x=True, do_scroll_y=True)
        grid = GridLayout(cols=11, spacing=(dp(4), dp(6)) if is_mob else (4, 6), size_hint_x=None if is_mob else 1, size_hint_y=None, padding=5)
        grid.bind(minimum_height=grid.setter('height'))

        col_w_mdm = [dp(80), dp(155), dp(75), dp(75), dp(75), dp(75), dp(75), dp(80), dp(80), dp(80), dp(85)] if is_mob else [75, 140, 65, 65, 65, 65, 65, 70, 70, 70, 80]
        if is_mob:
            grid.width = sum(col_w_mdm)
        grid.cols_minimum = {i: col_w_mdm[i] for i in range(11)}

        headers = ['DATE/DAY', 'MDM MENU\nCHART', 'TOTAL\nPRES', 'MDM\nOPTED', 'HAND\nWASH', 'WEDS\nMILK', 'MON/TUE\nFRUITS', 'FRI/SAT\nHALWA', 'WHEAT\n(KG)', 'RICE\n(KG)', 'CONV\nCOST']
        for i, h in enumerate(headers):
            lbl_h = Label(text=h, bold=True, color=(0,0,0,1), size_hint_x=None if is_mob else 1, width=col_w_mdm[i], size_hint_y=None, height=dp(48) if is_mob else 45, font_size=sp(11.5) if is_mob else 11, halign='center', valign='middle')
            lbl_h.bind(size=lbl_h.setter('text_size'))
            grid.add_widget(lbl_h)

        menu_chart_map = {0: 'Roti + Veg + Fruits', 1: 'Rice + Daal', 2: 'Tahri + Milk', 3: 'Roti + Veg', 4: 'Tahri + Halwa', 5: 'Rice + Daal'}
        self.t_pres_list, self.m_opt_list, self.h_wash_list, self.fruits_list, self.suppl_list = [], [], [], [], []
        self.wheat_list, self.rice_list, self.cost_list = [], [], []
        row_h_mdm = dp(42) if is_mob else 38

        for d in range(1, total_days + 1):
            from datetime import datetime
            try:
                dt_obj = datetime(y_val, m_num, d); day_name = dt_obj.strftime('%A'); w_day = dt_obj.weekday()
            except Exception:
                day_name = "Sunday"; w_day = 6

            if w_day == 6:
                grid.add_widget(Label(text=f"{d} (Sun)", color=(0.8,0.1,0.1,1), size_hint_x=None if is_mob else 1, width=col_w_mdm[0], size_hint_y=None, height=row_h_mdm, font_size=sp(12) if is_mob else 11, bold=True))
                grid.add_widget(Label(text='SUNDAY - CLOSED', color=(0.4,0.4,0.4,1), size_hint_x=None if is_mob else 1, width=col_w_mdm[1], size_hint_y=None, height=row_h_mdm, font_size=sp(12) if is_mob else 14, bold=True))
                for i in range(2, 11):
                    grid.add_widget(Label(text='---', color=(0.7,0.7,0.7,1), size_hint_x=None if is_mob else 1, width=col_w_mdm[i], size_hint_y=None, height=row_h_mdm))
                continue
            ref_fri_day = d if w_day == 4 else (d - 1 if w_day == 5 else 0)
            is_halwa_eligible = (w_day in (4, 5) and ref_fri_day >= 1 and self._is_nutrient_halwa_period(y_val, m_num, ref_fri_day))
            h_type_lbl, _ = self._get_friday_halwa_info(ref_fri_day) if is_halwa_eligible else ("", 0.0)
            menu_txt = f"Tahri + {h_type_lbl.split()[0]}" if (w_day == 4 and is_halwa_eligible) else menu_chart_map.get(w_day, 'Special Meal')

            grid.add_widget(Label(text=f"{d} ({day_name[:3]})", color=(0,0,0,1), size_hint_x=None if is_mob else 1, width=col_w_mdm[0], size_hint_y=None, height=row_h_mdm, font_size=sp(12) if is_mob else 11, bold=True))
            lbl_menu = Label(text=menu_txt, color=(0.02, 0.3, 0.6, 1), size_hint_x=None if is_mob else 1, width=col_w_mdm[1], size_hint_y=None, height=row_h_mdm, font_size=sp(11) if is_mob else 10.5, bold=True, halign='center', valign='middle')
            lbl_menu.bind(size=lbl_menu.setter('text_size'))
            grid.add_widget(lbl_menu)

            s_rec = saved_day_map.get(str(d), {})
            init_tp = str(s_rec.get('Total Present', '0')).split('.')[0].strip() or '0'
            init_mo = str(s_rec.get('MDM Opted', '0')).strip() or '0'
            if init_mo.endswith('.0'): init_mo = init_mo[:-2]
            init_hw = str(s_rec.get('Hand Wash', '0')).split('.')[0].strip() or '0'

            t_pres = CustomText(text=init_tp, size_hint_x=None if is_mob else 1, width=col_w_mdm[2], size_hint_y=None, height=row_h_mdm, halign='center', only_digits=True, max_chars=4)
            m_opt = CustomText(text=init_mo, size_hint_x=None if is_mob else 1, width=col_w_mdm[3], size_hint_y=None, height=row_h_mdm, halign='center', only_digits=True, max_chars=4)
            h_wash = CustomText(text=init_hw, size_hint_x=None if is_mob else 1, width=col_w_mdm[4], size_hint_y=None, height=row_h_mdm, halign='center', only_digits=True, max_chars=4)

            if w_day == 2:
                mk_saved = str(s_rec.get('Milk Distributed', 'YES')).strip().upper()
                mk_txt = mk_saved if mk_saved in ('YES', 'NO') else 'YES'
                milk_chk = CustomButton(text=mk_txt, background_color=(0.05,0.5,0.1,1) if mk_txt=='YES' else (0.7,0.1,0.1,1), size_hint_x=None if is_mob else 1, width=col_w_mdm[5], size_hint_y=None, height=row_h_mdm, font_size=sp(12) if is_mob else 11, bold=True)
                milk_chk.bind(on_press=lambda btn: [setattr(btn, 'text', 'YES' if btn.text=='NO' else 'NO'), setattr(btn, 'background_color', (0.05,0.5,0.1,1) if btn.text=='YES' else (0.7,0.1,0.1,1))])
            else:
                milk_chk = Label(text='---', size_hint_x=None if is_mob else 1, width=col_w_mdm[5], size_hint_y=None, height=row_h_mdm)

            # सोमवार (0) और मंगलवार (1) दोनों के बॉक्स हमेशा खुले रहें और बदलाव पर नीचे कुल योग अपडेट करें
            init_fr = str(s_rec.get('Fruit Distributed', '0')).split('.')[0].strip() or '0'
            if w_day in (0, 1):
                fruit_lbl = CustomText(text=init_fr, size_hint_x=None if is_mob else 1, width=col_w_mdm[6], size_hint_y=None, height=row_h_mdm, halign='center', only_digits=True, max_chars=4)
                fruit_lbl.bind(text=lambda ins, v: self.update_mdm_grand_totals())
            else:
                fruit_lbl = CustomText(text='---', disabled=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[6], size_hint_y=None, height=row_h_mdm, halign='center')

            # शुक्रवार (4) और शनिवार (5) दोनों के बॉक्स हमेशा खुले रहें और बदलाव पर नीचे कुल योग अपडेट करें
            init_sp = str(s_rec.get('Supplement Served', '0')).split('.')[0].strip() or '0'
            if w_day == 4 and is_halwa_eligible and str(d) not in saved_day_map and init_mo.isdigit() and int(init_mo) > 0:
                init_sp = init_mo

            if is_halwa_eligible:
                suppl_in = CustomText(text=init_sp, size_hint_x=None if is_mob else 1, width=col_w_mdm[7], size_hint_y=None, height=row_h_mdm, halign='center', only_digits=True, max_chars=4)
                suppl_in.bind(text=lambda ins, v: self.update_mdm_grand_totals())
            else:
                suppl_in = CustomText(text='---', disabled=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[7], size_hint_y=None, height=row_h_mdm, halign='center')

            wheat_lbl = Label(text='0.00', color=(0,0,0,1), bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[8], size_hint_y=None, height=row_h_mdm)
            rice_lbl = Label(text='0.00', color=(0,0,0,1), bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[9], size_hint_y=None, height=row_h_mdm)
            cost_lbl = Label(text='0.00', color=(0,0,0,1), bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[10], size_hint_y=None, height=row_h_mdm)

            def make_live_calc(tp=t_pres, mo=m_opt, hw=h_wash, sp=suppl_in, fl=fruit_lbl, wl=wheat_lbl, rl=rice_lbl, cl=cost_lbl, wd=w_day, fri_h=is_halwa_eligible):
                def calc_func(instance=None, value=None):
                    if tp.text.strip() == "0":
                        mo.text = "HOLIDAY"; hw.text = "0"; wl.text = "0.00"; rl.text = "0.00"; cl.text = "0.00"
                        if fri_h and hasattr(sp, 'text'): sp.text = "0"
                        if wd == 0: fl.text = "0"
                        self.update_mdm_grand_totals(); return
                    if mo.text == "HOLIDAY": mo.text = "0"
                    try: count = int(mo.text.strip()) if mo.text.strip() else 0
                    except Exception: count = 0
                    if wd == 0 and instance in (tp, mo):
                        fl.text = str(count)
                    if fri_h and wd == 4 and hasattr(sp, 'text') and instance in (tp, mo):
                        sp.text = str(count)
                    total_grain = (count * 100) / 1000.0
                    if wd == 0 or wd == 3:
                        wl.text = f"{total_grain:.2f}"; rl.text = "0.00"
                    else:
                        wl.text = "0.00"; rl.text = f"{total_grain:.2f}"
                    curr_rate = self._get_mdm_conversion_rate()
                    cl.text = f"{(count * curr_rate):.2f}"
                    self.update_mdm_grand_totals()
                return calc_func

            calc_fn = make_live_calc()
            m_opt.bind(text=calc_fn); t_pres.bind(text=calc_fn); h_wash.bind(text=calc_fn)

            grid.add_widget(t_pres); grid.add_widget(m_opt); grid.add_widget(h_wash); grid.add_widget(milk_chk)
            grid.add_widget(fruit_lbl); grid.add_widget(suppl_in); grid.add_widget(wheat_lbl); grid.add_widget(rice_lbl); grid.add_widget(cost_lbl)

            dynamic_inputs.extend([t_pres, m_opt, h_wash])
            if w_day == 2: dynamic_inputs.append(milk_chk)
            if w_day in (0, 1): dynamic_inputs.append(fruit_lbl)
            if is_halwa_eligible: dynamic_inputs.append(suppl_in)

            self.mdm_fields[str(d)] = (t_pres, m_opt, h_wash, milk_chk, fruit_lbl, wheat_lbl, rice_lbl, cost_lbl, day_name, suppl_in)
            self.t_pres_list.append(t_pres); self.m_opt_list.append(m_opt); self.h_wash_list.append(h_wash)
            self.fruits_list.append(fruit_lbl); self.suppl_list.append(suppl_in)
            self.wheat_list.append(wheat_lbl); self.rice_list.append(rice_lbl); self.cost_list.append(cost_lbl)
            calc_fn()

        grid.add_widget(Label(text="TOTAL", color=(0.8,0.1,0.1,1), font_size=sp(12) if is_mob else 12, bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[0], size_hint_y=None, height=row_h_mdm))
        grid.add_widget(Label(text="Monthly Sum", color=(0,0,0,1), font_size=sp(11.5) if is_mob else 11, bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[1], size_hint_y=None, height=row_h_mdm))
        self.tot_pres_lbl = Label(text="0", color=(0,0,0,1), bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[2], size_hint_y=None, height=row_h_mdm)
        self.tot_opt_lbl = Label(text="0", color=(0,0,0,1), bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[3], size_hint_y=None, height=row_h_mdm)
        self.tot_wash_lbl = Label(text="0", color=(0,0,0,1), bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[4], size_hint_y=None, height=row_h_mdm)
        grid.add_widget(self.tot_pres_lbl); grid.add_widget(self.tot_opt_lbl); grid.add_widget(self.tot_wash_lbl)
        grid.add_widget(Label(text="---", size_hint_x=None if is_mob else 1, width=col_w_mdm[5], size_hint_y=None, height=row_h_mdm))
        self.tot_fruit_lbl = Label(text="0", color=(0,0,0,1), bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[6], size_hint_y=None, height=row_h_mdm)
        self.tot_suppl_lbl = Label(text="0", color=(0,0,0,1), bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[7], size_hint_y=None, height=row_h_mdm)
        self.tot_wheat_lbl = Label(text="0.00", color=(0,0,0,1), bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[8], size_hint_y=None, height=row_h_mdm)
        self.tot_rice_lbl = Label(text="0.00", color=(0,0,0,1), bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[9], size_hint_y=None, height=row_h_mdm)
        self.tot_cost_lbl = Label(text="0.00", color=(0.8,0.1,0.1,1), bold=True, size_hint_x=None if is_mob else 1, width=col_w_mdm[10], size_hint_y=None, height=row_h_mdm)

        grid.add_widget(self.tot_fruit_lbl); grid.add_widget(self.tot_suppl_lbl)
        grid.add_widget(self.tot_wheat_lbl); grid.add_widget(self.tot_rice_lbl); grid.add_widget(self.tot_cost_lbl)
        scroll.add_widget(grid)
        self.mdm_grid_box.add_widget(scroll)

        for d_chk in sorted(int(k) for k in self.mdm_fields.keys() if str(k).isdigit()):
            tp_c, mo_c, hw_c, mk_c, fl_c, wl_c, rl_c, cl_c, dy_c, sp_c = self.mdm_fields[str(d_chk)]
            next_k = str(d_chk + 1)
            if dy_c == 'Monday' and next_k in self.mdm_fields:
                tp_n, mo_n, hw_n, mk_n, fl_n, wl_n, rl_n, cl_n, dy_n, sp_n = self.mdm_fields[next_k]
                if tp_c.text.strip() == '0' and mo_n.text.strip().isdigit() and int(mo_n.text.strip()) > 0 and next_k not in saved_day_map:
                    fl_n.text = mo_n.text.strip()
            elif dy_c == 'Friday' and self._is_nutrient_halwa_period(y_val, m_num, d_chk) and next_k in self.mdm_fields:
                tp_n, mo_n, hw_n, mk_n, fl_n, wl_n, rl_n, cl_n, dy_n, sp_n = self.mdm_fields[next_k]
                if tp_c.text.strip() == '0' and mo_n.text.strip().isdigit() and int(mo_n.text.strip()) > 0 and next_k not in saved_day_map:
                    sp_n.text = mo_n.text.strip()

        self.update_mdm_grand_totals()

    def update_mdm_grand_totals(self):
        try:
            if not hasattr(self, 'tot_pres_lbl'):
                return
            self.tot_pres_lbl.text = str(sum(int(x.text.strip()) for x in self.t_pres_list if hasattr(x, 'text') and x.text.strip().isdigit()))
            self.tot_opt_lbl.text = str(sum(int(x.text.strip()) for x in self.m_opt_list if hasattr(x, 'text') and x.text.strip().isdigit()))
            self.tot_wash_lbl.text = str(sum(int(x.text.strip()) for x in self.h_wash_list if hasattr(x, 'text') and x.text.strip().isdigit()))
            self.tot_suppl_lbl.text = str(sum(int(x.text.strip()) for x in self.suppl_list if hasattr(x, 'text') and x.text.strip().isdigit()))
            self.tot_fruit_lbl.text = str(sum(int(x.text.strip()) for x in self.fruits_list if hasattr(x, 'text') and x.text.strip().isdigit()))
            self.tot_wheat_lbl.text = f"{sum(float(x.text.strip()) for x in self.wheat_list if x.text.strip() not in ['', 'HOLIDAY']):.2f}"
            self.tot_rice_lbl.text = f"{sum(float(x.text.strip()) for x in self.rice_list if x.text.strip() not in ['', 'HOLIDAY']):.2f}"
            self.tot_cost_lbl.text = f"Rs.{sum(float(x.text.strip()) for x in self.cost_list if x.text.strip() not in ['', 'HOLIDAY']):.2f}"
        except Exception:
            pass

    def save_mdm_data(self, instance):
        if not self.mdm_fields:
            return
        import time
        now_ts = time.time()
        if now_ts - getattr(self, '_last_mdm_save_ts', 0) < 2.0:
            return
        self._last_mdm_save_ts = now_ts

        m_name = self.mdm_month_spinner.text.strip()
        y_val = int(self.mdm_year_spinner.text.strip())
        full_period = f"{m_name}-{y_val}"
        months_num = {'January':1, 'February':2, 'March':3, 'April':4, 'May':5, 'June':6, 'July':7, 'August':8, 'September':9, 'October':10, 'November':11, 'December':12}
        m_num = months_num[m_name]

        mdm_records = []
        for d, (tp, mo, hw, mk, fl, wl, rl, cl, dy, sp) in self.mdm_fields.items():
            if dy == "Sunday":
                continue
            d_int = int(d)
            m_text = mk.text if hasattr(mk, 'text') else "NO"
            fr_cnt = fl.text.strip() if (hasattr(fl, 'text') and fl.text.strip().isdigit()) else "0"
            sp_cnt = int(sp.text.strip()) if (hasattr(sp, 'text') and sp.text.strip().isdigit()) else 0

            ref_fri_d = d_int if dy == "Friday" else (d_int - 1 if dy == "Saturday" else 0)
            is_fri_h = (dy in ("Friday", "Saturday") and ref_fri_d >= 1 and sp_cnt > 0 and self._is_nutrient_halwa_period(y_val, m_num, ref_fri_d))
            h_type, h_rate = self._get_friday_halwa_info(ref_fri_d) if is_fri_h else ("---", 0.0)
            h_cost = round(sp_cnt * h_rate, 2) if is_fri_h else 0.0

            mdm_records.append({
                'Month-Year': full_period,
                'Date': str(d),
                'Day': dy,
                'Total Present': tp.text.strip(),
                'MDM Opted': mo.text.strip(),
                'Hand Wash': hw.text.strip(),
                'Milk Distributed': m_text,
                'Fruit Distributed': fr_cnt,
                'Supplement Served': str(sp_cnt),
                'Halwa Type': h_type,
                'Halwa Rate': f"{h_rate:.2f}",
                'Halwa Cost': f"{h_cost:.2f}",
                'Wheat_KG': wl.text.strip(),
                'Rice_KG': rl.text.strip(),
                'Conversion Cost': cl.text.replace('Rs.', '').strip()
            })

        try:
            mdm_file = 'MDM_Database.xlsx'
            new_df = pd.DataFrame(mdm_records)
            if not os.path.exists(mdm_file):
                new_df.to_excel(mdm_file, index=False)
            else:
                old_df = pd.read_excel(mdm_file, dtype=str)
                kept_rows = [
                    dict(ro) for _, ro in old_df.iterrows()
                    if str(ro.get('Month-Year', '')).strip().replace(' ', '').lower() not in ('', 'nan', 'none', full_period.replace(' ', '').lower())
                ]
                final_df = pd.concat([pd.DataFrame(kept_rows, columns=list(new_df.columns)), new_df], ignore_index=True)
                final_df = final_df.drop_duplicates(subset=['Month-Year', 'Date'], keep='last')
                final_df.to_excel(mdm_file, index=False)

            self.popup('Success', f'MDM Register ({full_period}) saved cleanly with 15 columns (No Duplicates)!')
            self.show_welcome(force_reload=True)
        except Exception as e:
            self.popup('Storage Error', f"Close Excel file if open! Error: {str(e)}")

    # 🍱 📷 [AI MDM REGISTER SCANNER]: MDM पंजिका के फोटो से दैनिक संख्या ऑटो-फ़ीड करना
    def open_mdm_register_scanner_popup(self, instance=None):
        if not getattr(self, 'mdm_fields', None):
            self.popup('Alert', 'MDM grid is not loaded yet!')
            return

        is_mob = (kivy_platform != 'win')
        api_cfg_file = os.path.join(DATA_DIR, 'Gemini_API_Config.txt')
        saved_key = ''
        if os.path.exists(api_cfg_file):
            try:
                with open(api_cfg_file, 'r', encoding='utf-8') as fk:
                    saved_key = fk.read().strip()
            except Exception:
                pass

        self._scanned_mdm_pages = []
        pl = BoxLayout(orientation='vertical', padding=dp(14) if is_mob else 18, spacing=dp(9))
        lbl_i = Label(text='Add 1 or more photos of MDM Daily Register & click SCAN.\nAI will auto-fill Total Present, MDM Opted & Hand Wash for each date.', color=(1, 1, 1, 1), font_size=sp(12.5), size_hint_y=None, height=dp(44), halign='left')
        lbl_i.bind(size=lbl_i.setter('text_size'))
        pl.add_widget(lbl_i)

        in_key = CustomText(text=saved_key, hint_text='Paste Gemini API Key', password=True, multiline=False, size_hint_y=None, height=dp(42))
        pl.add_widget(in_key)

        row_add = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
        btn_cam = Button(text='📷 + CAMERA PAGE', background_normal='', background_color=(0.08, 0.42, 0.78, 1), bold=True, font_size=sp(12))
        btn_gal = Button(text='🖼️ + GALLERY PAGES', background_normal='', background_color=(0.25, 0.35, 0.45, 1), bold=True, font_size=sp(12))
        row_add.add_widget(btn_cam); row_add.add_widget(btn_gal)
        pl.add_widget(row_add)

        st_lbl = Label(text='Pages Selected: 0', color=(1, 1, 0.6, 1), bold=True, font_size=sp(13), size_hint_y=None, height=dp(26))
        pl.add_widget(st_lbl)

        row_act = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
        btn_go = Button(text='🚀 SCAN & AUTO-FILL MDM', background_normal='', background_color=(0.05, 0.58, 0.25, 1), bold=True, font_size=sp(12))
        btn_cls = Button(text='CLOSE', size_hint_x=0.35, background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12))
        row_act.add_widget(btn_go); row_act.add_widget(btn_cls)
        pl.add_widget(row_act)

        pop = Popup(title='Smart MDM Register Photo Scanner', content=pl, size_hint=(0.94, 0.62) if is_mob else (0.54, 0.50), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        btn_cls.bind(on_press=pop.dismiss)

        def _add_mdm_pgs(plist):
            if isinstance(plist, str): plist = [plist]
            for p in plist:
                if p and os.path.exists(p) and p not in self._scanned_mdm_pages:
                    self._scanned_mdm_pages.append(p)
            st_lbl.text = f'Pages Added: {len(self._scanned_mdm_pages)}'

        def _capture_mdm_cam_page(x):
            import random
            tmp_mdm = os.path.join(DATA_DIR, f'mdm_scan_{len(self._scanned_mdm_pages)+1}_{random.randint(100,999)}.jpg')
            if kivy_platform == 'win':
                try:
                    import cv2
                    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                    ret, frame = cap.read()
                    cap.release()
                    if ret:
                        cv2.imwrite(tmp_mdm, frame)
                        _add_mdm_pgs([tmp_mdm])
                    else:
                        select_multiple_images_cross_platform("Select MDM Register Pages", _add_mdm_pgs)
                except Exception:
                    select_multiple_images_cross_platform("Select MDM Register Pages", _add_mdm_pgs)
            else:
                try:
                    from jnius import autoclass
                    from android import activity
                    PythonActivity = autoclass('org.kivy.android.PythonActivity')
                    Intent = autoclass('android.content.Intent')
                    MediaStore = autoclass('android.provider.MediaStore')
                    FileOutputStream = autoclass('java.io.FileOutputStream')
                    CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')

                    def _on_mdm_cam_res(req_c, res_c, intent):
                        if req_c == 9018:
                            try:
                                activity.unbind(on_activity_result=_on_mdm_cam_res)
                            except Exception:
                                pass
                            if res_c == -1 and intent is not None:
                                try:
                                    ext_b = intent.getExtras()
                                    if ext_b is not None and ext_b.get("data") is not None:
                                        fos = FileOutputStream(tmp_mdm)
                                        ext_b.get("data").compress(CompressFormat.JPEG, 92, fos)
                                        fos.close()
                                        Clock.schedule_once(lambda dt: _add_mdm_pgs([tmp_mdm]), 0.1)
                                        return
                                    d_uri = intent.getData()
                                    if d_uri is not None:
                                        res_obj = PythonActivity.mActivity.getContentResolver()
                                        inp = res_obj.openInputStream(d_uri)
                                        with open(tmp_mdm, "wb") as fo:
                                            buf = bytearray(8192)
                                            while True:
                                                n = inp.read(buf)
                                                if n <= 0:
                                                    break
                                                fo.write(bytes(buf[:n]))
                                        inp.close()
                                        Clock.schedule_once(lambda dt: _add_mdm_pgs([tmp_mdm]), 0.1)
                                except Exception as cam_e:
                                    print("MDM Cam Save Error:", str(cam_e))

                    activity.bind(on_activity_result=_on_mdm_cam_res)
                    PythonActivity.mActivity.startActivityForResult(Intent(MediaStore.ACTION_IMAGE_CAPTURE), 9018)
                except Exception as err:
                    self.popup('Camera Error', str(err))

        btn_cam.bind(on_press=_capture_mdm_cam_page)

        btn_gal.bind(on_press=lambda x: select_multiple_images_cross_platform("Select MDM Register Pages", _add_mdm_pgs))

        def _scan_mdm_now(x):
            api_key = in_key.text.strip()
            if not api_key or not self._scanned_mdm_pages:
                self.popup('Alert', 'Please enter API Key and select at least 1 MDM page photo!'); return
            try:
                with open(api_cfg_file, 'w', encoding='utf-8') as fk: fk.write(api_key)
            except Exception: pass

            st_lbl.text = '⏳ Reading MDM Register... Please wait!'
            btn_go.disabled = True
            pages_cp = list(self._scanned_mdm_pages)
            m_txt = self.mdm_month_spinner.text

            def _bg_mdm():
                try:
                    import base64, json, ssl, urllib.request
                    parts = [{"text": (
                        f"You are reading a school Mid-Day Meal (MDM) register for {m_txt}. "
                        "Extract date-wise numbers (day number 1 to 31) for Total Present students, MDM Opted (students who ate meal), Hand Wash count, and Supplement count (if any). "
                        "If a date is marked Holiday/Avkash, set total_present=0 and mdm_opted=0. "
                        "Return ONLY a valid JSON array: [{\"day\": 1, \"total_present\": 65, \"mdm_opted\": 62, \"hand_wash\": 62, \"supplement\": 0}]."
                    )}]
                    for p_im in pages_cp:
                        with open(p_im, 'rb') as fi:
                            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(fi.read()).decode('utf-8')}})

                    raw_t = self._call_gemini_vision_api(api_key, parts, timeout_sec=90)
                    rows_out = json.loads(raw_t)

                    def _fill_mdm(dt):
                        cnt = 0
                        for item in rows_out:
                            d_key = str(int(float(item.get('day', 0))))
                            if d_key in self.mdm_fields:
                                tp_w, mo_w, hw_w, mk_w, fl_w, wl_w, rl_w, cl_w, dy_s, sp_w = self.mdm_fields[d_key]
                                tp_v = str(int(float(item.get('total_present', 0))))
                                mo_v = str(int(float(item.get('mdm_opted', 0))))
                                hw_v = str(int(float(item.get('hand_wash', mo_v))))
                                tp_w.text = tp_v
                                if tp_v != '0':
                                    mo_w.text = mo_v
                                    hw_w.text = hw_v
                                    if hasattr(sp_w, 'text') and not sp_w.disabled:
                                        sp_w.text = str(int(float(item.get('supplement', 0))))
                                cnt += 1
                        self.update_mdm_grand_totals()
                        btn_go.disabled = False
                        pop.dismiss()
                        self.popup('MDM Scan Complete', f"✅ {cnt} days of MDM data auto-filled!\nWheat, Rice & Cost calculated automatically.")
                    Clock.schedule_once(_fill_mdm, 0)
                except Exception as ex:
                    err_m = str(ex)
                    Clock.schedule_once(lambda dt: [setattr(btn_go, 'disabled', False), self.popup('Scan Error', err_m)], 0)
                finally:
                    self._cleanup_temp_scan_images(pages_cp)

            import threading
            threading.Thread(target=_bg_mdm, daemon=True).start()

        btn_go.bind(on_press=_scan_mdm_now)
        pop.open()

    def load_mdm_financial_ledger_ui(self):
        self.mdm_sub_box.clear_widgets()
        MDM_ACC_FILE = os.path.join(os.getcwd(), 'MDM_Account_Database.xlsx')

        from kivy.uix.widget import Widget
        from kivy.graphics import Color, Rectangle

        last_final_balance = 0.00
        if os.path.exists(MDM_ACC_FILE):
            try:
                df_b = pd.read_excel(MDM_ACC_FILE, dtype=str)
                for _, r_b in df_b.iterrows():
                    val_fb = str(r_b.get('Final Balance', '')).strip()
                    if val_fb and val_fb.lower() != 'nan':
                        last_final_balance = float(val_fb)
            except Exception:
                pass

        is_mob = (kivy_platform != 'win')
        from datetime import datetime
        current_date_str = datetime.now().strftime("%d-%m-%Y")

        # 📝 [भाग ए]: वित्तीय ट्रांजैक्शन इनपुट फॉर्म पैनल (Cheque Issued To सहित)
        form_grid = GridLayout(cols=2 if is_mob else 4, size_hint_y=None, height=dp(415) if is_mob else 175, spacing=dp(8) if is_mob else 14, padding=dp(6) if is_mob else 10)

        lbl_fs = sp(12.5) if is_mob else 13
        inp_h = dp(42) if is_mob else 36
        inp_fs = sp(14) if is_mob else 14
        inp_pad = [dp(6), dp(6)] if is_mob else [6, 6]

        form_grid.add_widget(Label(text='Transaction Type:', color=(0, 0, 0, 1), bold=True, font_size=lbl_fs))
        self.f_tx_type = CustomSpinner(text='Conversion Cost', values=('Conversion Cost', 'Fruits Cost', 'MME', 'Nutrition Supplement Cost', 'Interest', 'LPG Subsidy', 'Others'), size_hint_y=None, height=inp_h)
        form_grid.add_widget(self.f_tx_type)

        form_grid.add_widget(Label(text='Amount Received Date:', color=(0, 0, 0, 1), bold=True, font_size=lbl_fs))
        self.f_rec_date = TextInput(text=current_date_str, multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad)
        form_grid.add_widget(self.f_rec_date)

        form_grid.add_widget(Label(text='Opening Balance (Rs):', color=(0, 0, 0, 1), bold=True, font_size=lbl_fs))
        self.f_open_bal = TextInput(text=f"{last_final_balance:.2f}", multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad)
        form_grid.add_widget(self.f_open_bal)

        form_grid.add_widget(Label(text='Amount Received (Rs):', color=(0, 0, 0, 1), bold=True, font_size=lbl_fs))
        self.f_rec_amt = TextInput(text='0.00', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad)
        form_grid.add_widget(self.f_rec_amt)

        form_grid.add_widget(Label(text='Expenditure Date:', color=(0, 0, 0, 1), bold=True, font_size=lbl_fs))
        self.f_exp_date = TextInput(text=current_date_str, multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad)
        form_grid.add_widget(self.f_exp_date)

        form_grid.add_widget(Label(text='Expenditure Amount (Rs):', color=(0, 0, 0, 1), bold=True, font_size=lbl_fs))
        self.f_exp_amt = TextInput(text='0.00', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad)
        form_grid.add_widget(self.f_exp_amt)

        form_grid.add_widget(Label(text='Cheque Issued To:', color=(0, 0, 0, 1), bold=True, font_size=lbl_fs))
        self.f_cheque_to = TextInput(text='', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad, hint_text="Payee / Vendor Name")
        form_grid.add_widget(self.f_cheque_to)

        form_grid.add_widget(Label(text='Cheque / Reference No:', color=(0, 0, 0, 1), bold=True, font_size=lbl_fs))
        self.f_cheque = TextInput(text='', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad, hint_text="Enter Number Here")
        form_grid.add_widget(self.f_cheque)
        self.mdm_sub_box.add_widget(form_grid)

        self.mdm_sub_box.add_widget(Widget(size_hint_y=None, height=dp(10) if is_mob else 20))

        # 🎛️ ३ मुख्य बटन्स एक्शन बार पैनल
        btn_action_bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 45, spacing=dp(10) if is_mob else 15, padding=(dp(4), 0) if is_mob else (20, 0, 20, 0))
        if is_mob:
            btn_action_bar.size_hint_x = None
            btn_action_bar.bind(minimum_width=btn_action_bar.setter('width'))

        btn_print_m_ledg = Button(text='🖨️ PRINT MONTHLY', background_color=(0.1, 0.55, 0.4, 1), bold=True, font_size=sp(12) if is_mob else 12, size_hint_x=None if is_mob else 1, width=dp(165))
        btn_print_a_ledg = Button(text='🏛️ PRINT ANNUAL', background_color=(0.05, 0.35, 0.6, 1), bold=True, font_size=sp(12) if is_mob else 12, size_hint_x=None if is_mob else 1, width=dp(165))
        btn_save_tx = Button(text='💾 LOCK & SAVE', background_color=(0.05, 0.55, 0.2, 1), bold=True, font_size=sp(12) if is_mob else 12, size_hint_x=None if is_mob else 1, width=dp(165))

        btn_print_m_ledg.bind(on_press=lambda x: self.generate_mdm_ledger_report_pdf(is_annual=False))
        btn_print_a_ledg.bind(on_press=lambda x: self.generate_mdm_ledger_report_pdf(is_annual=True))
        btn_save_tx.bind(on_press=self.action_process_and_save_mdm_ledger)

        btn_action_bar.add_widget(btn_print_m_ledg); btn_action_bar.add_widget(btn_print_a_ledg); btn_action_bar.add_widget(btn_save_tx)
        if is_mob:
            act_scroll = ScrollView(size_hint=(1, None), height=dp(52), do_scroll_x=True, do_scroll_y=False)
            act_scroll.add_widget(btn_action_bar)
            self.mdm_sub_box.add_widget(act_scroll)
        else:
            self.mdm_sub_box.add_widget(btn_action_bar)

        self.mdm_sub_box.add_widget(Widget(size_hint_y=None, height=dp(8) if is_mob else 15))
        self.f_tx_type.bind(text=lambda spinner, text: self.refresh_mdm_head_opening_balance(text))
        # 📜 [भाग बी - लाइव पासबुक तालिका: ११ कॉलम्स (CHEQUE ISSUED TO सहित)]
        scroll = ScrollView(do_scroll_x=True, do_scroll_y=True)
        grid_table = GridLayout(cols=11, spacing=(1, 1), size_hint_x=None if is_mob else 1, size_hint_y=None, padding=(5, 5, 5, 6))
        grid_table.bind(minimum_height=grid_table.setter('height'))

        col_w_ledg = [dp(135), dp(95), dp(90), dp(95), dp(95), dp(95), dp(95), dp(140), dp(105), dp(95), dp(60)] if is_mob else [125, 82, 78, 82, 82, 82, 82, 130, 90, 82, 48]
        if is_mob:
            grid_table.width = sum(col_w_ledg)
        grid_table.cols_minimum = {i: col_w_ledg[i] for i in range(11)}

        with grid_table.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            self.gt_bg = Rectangle(size=grid_table.size, pos=grid_table.pos)
        grid_table.bind(size=lambda ins, val: setattr(self.gt_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.gt_bg, 'pos', ins.pos))

        def make_cell_lbl(txt, bg_col, col_idx, is_bold=False, txt_col=(0, 0, 0, 1)):
            lbl = Label(text=txt, color=txt_col, bold=is_bold, font_size=sp(11.5) if is_mob else 11, size_hint_x=None if is_mob else 1, width=col_w_ledg[col_idx], size_hint_y=None, height=dp(38) if is_mob else 36, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(*bg_col)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl

        headers_ledger = ['TX TYPE', 'REC DATE', 'OPENING', 'RECEIVED', 'TOTAL BAL', 'EXP DATE', 'EXPENSE', 'ISSUED TO', 'CHEQUE NO', 'FINAL BAL', 'ACTION']
        for i, h in enumerate(headers_ledger):
            grid_table.add_widget(make_cell_lbl(h, (0.05, 0.25, 0.45, 1), i, is_bold=True, txt_col=(1, 1, 1, 1)))

        if os.path.exists(MDM_ACC_FILE):
            try:
                df_ledger = pd.read_excel(MDM_ACC_FILE, dtype=str)
                for idx, row in df_ledger.iterrows():
                    c_bg = (0.98, 0.97, 0.94, 1) if idx % 2 == 0 else (0.94, 0.95, 0.92, 1)
                    issued_to_val = str(row.get('Cheque Issued To', '---')).strip()
                    if issued_to_val.lower() in ['', 'nan', 'none']:
                        issued_to_val = '---'

                    grid_table.add_widget(make_cell_lbl(str(row.get('Transaction Type', '')), c_bg, 0))
                    grid_table.add_widget(make_cell_lbl(str(row.get('Received Date', '')), c_bg, 1))
                    grid_table.add_widget(make_cell_lbl(f"{float(row.get('Opening Balance', 0) or 0):.2f}", c_bg, 2))
                    grid_table.add_widget(make_cell_lbl(f"+{float(row.get('Amount Received', 0) or 0):.2f}", c_bg, 3, is_bold=True, txt_col=(0, 0.5, 0, 1)))
                    grid_table.add_widget(make_cell_lbl(f"{float(row.get('Total Balance', 0) or 0):.2f}", c_bg, 4))
                    grid_table.add_widget(make_cell_lbl(str(row.get('Expenditure Date', '')), c_bg, 5))
                    grid_table.add_widget(make_cell_lbl(f"-{float(row.get('Expenditure Amount', 0) or 0):.2f}", c_bg, 6, is_bold=True, txt_col=(0.75, 0, 0, 1)))
                    grid_table.add_widget(make_cell_lbl(issued_to_val, c_bg, 7))
                    grid_table.add_widget(make_cell_lbl(str(row.get('Cheque No', '')), c_bg, 8))
                    grid_table.add_widget(make_cell_lbl(f"{float(row.get('Final Balance', 0) or 0):.2f}", c_bg, 9, is_bold=True, txt_col=(0, 0.35, 0.7, 1)))

                    btn_cell = BoxLayout(size_hint_x=None if is_mob else 1, width=col_w_ledg[10], size_hint_y=None, height=dp(38) if is_mob else 36, padding=3)
                    with btn_cell.canvas.before:
                        Color(*c_bg)
                        btn_cell.rect = Rectangle(size=btn_cell.size, pos=btn_cell.pos)
                    btn_cell.bind(size=lambda ins, val: setattr(btn_cell.rect, 'size', ins.size), pos=lambda ins, val: setattr(btn_cell.rect, 'pos', ins.pos))

                    btn_del = Button(text='🗑', size_hint=(1, 1), background_color=(0.75, 0.1, 0.1, 1))
                    btn_del.bind(on_press=lambda x, row_idx=idx: self.delete_mdm_ledger_row(row_idx))
                    btn_cell.add_widget(btn_del)
                    grid_table.add_widget(btn_cell)
            except Exception:
                pass

        scroll.add_widget(grid_table); self.mdm_sub_box.add_widget(scroll)
        self.refresh_mdm_head_opening_balance(self.f_tx_type.text)

    def refresh_mdm_head_opening_balance(self, selected_head):
        MDM_ACC_FILE = 'MDM_Account_Database.xlsx'
        head_balance = 0.00
        if os.path.exists(MDM_ACC_FILE):
            try:
                df_b = pd.read_excel(MDM_ACC_FILE, dtype=str)
                for _, r_b in df_b.iterrows():
                    if str(r_b.get('Transaction Type', '')).strip().lower() == selected_head.strip().lower():
                        val_fb = str(r_b.get('Final Balance', '')).strip()
                        if val_fb and val_fb.lower() != 'nan':
                            head_balance = float(val_fb)
            except Exception:
                pass
        self.f_open_bal.text = f"{head_balance:.2f}"

    def action_process_and_save_mdm_ledger(self, instance):
        MDM_ACC_FILE = 'MDM_Account_Database.xlsx'
        try:
            tx_type = self.f_tx_type.text.strip()
            r_date = self.f_rec_date.text.strip()
            o_bal = self.f_open_bal.text.strip()
            r_amt = self.f_rec_amt.text.strip()
            e_date = self.f_exp_date.text.strip()
            e_amt = self.f_exp_amt.text.strip()
            chk_to = self.f_cheque_to.text.strip().upper() if self.f_cheque_to.text.strip() else "---"
            chk_no = self.f_cheque.text.strip() if self.f_cheque.text.strip() else "---"

            opening_bal = round(float(o_bal) if o_bal else 0.00, 2)
            received_amt = round(float(r_amt) if r_amt else 0.00, 2)
            expenditure_amt = round(float(e_amt) if e_amt else 0.00, 2)
            total_balance = round(opening_bal + received_amt, 2)
            final_balance = round(total_balance - expenditure_amt, 2)

            new_row = {
                'Transaction Type': str(tx_type),
                'Received Date': str(r_date),
                'Opening Balance': opening_bal,
                'Amount Received': received_amt,
                'Total Balance': total_balance,
                'Expenditure Date': str(e_date),
                'Expenditure Amount': expenditure_amt,
                'Cheque Issued To': str(chk_to),
                'Cheque No': str(chk_no),
                'Final Balance': final_balance
            }
            new_df = pd.DataFrame([new_row])
            if not os.path.exists(MDM_ACC_FILE):
                new_df.to_excel(MDM_ACC_FILE, index=False)
            else:
                old_df = pd.read_excel(MDM_ACC_FILE, dtype=str)
                pd.concat([old_df, new_df], ignore_index=True).to_excel(MDM_ACC_FILE, index=False)
            self.popup('Success', 'Transaction successfully locked into Passbook!')
            self.load_mdm_financial_ledger_ui()
        except Exception as e:
            self.popup('System Block Error', f"File writing error: {str(e)}")

    def delete_mdm_ledger_row(self, row_index):
        MDM_ACC_FILE = 'MDM_Account_Database.xlsx'
        try:
            if os.path.exists(MDM_ACC_FILE):
                df = pd.read_excel(MDM_ACC_FILE); df = df.drop(df.index[row_index]); df.to_excel(MDM_ACC_FILE, index=False); self.load_mdm_financial_ledger_ui()
        except: pass

    # 🌾 ✨ [OPTION 3: RATION GRAIN STOCK LEDGER COMPILER ENGINE] - मोबाइल + डेस्कटॉप सिंक
    def load_mdm_ration_stock_ui(self):
        self.mdm_sub_box.clear_widgets()
        RATION_FILE = 'MDM_Ration_Stock_Database.xlsx'
        is_mob = (kivy_platform != 'win')
        from kivy.uix.widget import Widget
        from kivy.graphics import Color, Rectangle
        
        last_w_bal, last_r_bal = 0.00, 0.00
        if os.path.exists(RATION_FILE):
            try:
                df_r = pd.read_excel(RATION_FILE, dtype=str)
                for _, r_row in df_r.iterrows():
                    vw = str(r_row.get('Final Wheat Stock', '')).strip()
                    vr = str(r_row.get('Final Rice Stock', '')).strip()
                    if vw and vw.lower() != 'nan': last_w_bal = float(vw)
                    if vr and vr.lower() != 'nan': last_r_bal = float(vr)
            except Exception: pass
            
        # 📦 [लेयर 1]: शुद्ध इनपुट फॉर्म ग्रिड (मोबाइल पर 2 कॉलम ताकि डिब्बे बड़े दिखें)
        form_grid = GridLayout(cols=2 if is_mob else 4, size_hint_y=None, height=dp(415) if is_mob else 165, spacing=dp(8) if is_mob else 12, padding=dp(6) if is_mob else 8)
        
        lbl_fs = sp(12.5) if is_mob else 13
        inp_h = dp(42) if is_mob else 36
        inp_fs = sp(14) if is_mob else 14
        inp_pad = [dp(6), dp(6)] if is_mob else [6, 6]

        form_grid.add_widget(Label(text='Select Month:', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.r_month = CustomSpinner(text='April', values=('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'), size_hint_y=None, height=inp_h)
        form_grid.add_widget(self.r_month)
        
        form_grid.add_widget(Label(text='Select Year:', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.r_year = CustomSpinner(text='2026', values=[str(x) for x in range(2020, 2036)], size_hint_y=None, height=inp_h)
        form_grid.add_widget(self.r_year)
        
        form_grid.add_widget(Label(text='Opening Wheat (KG):', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.r_op_wheat = TextInput(text=f"{last_w_bal:.2f}", multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad)
        form_grid.add_widget(self.r_op_wheat)
        
        form_grid.add_widget(Label(text='Opening Rice (KG):', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.r_op_rice = TextInput(text=f"{last_r_bal:.2f}", multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad)
        form_grid.add_widget(self.r_op_rice)
        
        form_grid.add_widget(Label(text='Wheat Received (KG):', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.r_rec_wheat = TextInput(text='0.00', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad)
        form_grid.add_widget(self.r_rec_wheat)
        
        form_grid.add_widget(Label(text='Rice Received (KG):', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.r_rec_rice = TextInput(text='0.00', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad)
        form_grid.add_widget(self.r_rec_rice)
        
        form_grid.add_widget(Label(text='Wheat Consumed (KG):', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.r_con_wheat = TextInput(text='0.00', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad)
        form_grid.add_widget(self.r_con_wheat)
        
        form_grid.add_widget(Label(text='Rice Consumed (KG):', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.r_con_rice = TextInput(text='0.00', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, padding=inp_pad)
        form_grid.add_widget(self.r_con_rice)
        self.mdm_sub_box.add_widget(form_grid)
        
        self.mdm_sub_box.add_widget(Widget(size_hint_y=None, height=dp(10) if is_mob else 40))
        
        btn_center_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 45, padding=(dp(20), 0) if is_mob else (240, 0, 240, 0))
        btn_save_rat = Button(text='💾 LOCK & SAVE RATION STOCK', background_color=(0.1, 0.45, 0.65, 1), bold=True, font_size=sp(13.5) if is_mob else 13, size_hint_y=None, height=dp(44) if is_mob else 38)
        btn_save_rat.bind(on_press=self.action_process_and_save_ration_stock)
        btn_center_box.add_widget(btn_save_rat)
        self.mdm_sub_box.add_widget(btn_center_box)
        
        self.mdm_sub_box.add_widget(Widget(size_hint_y=None, height=dp(8) if is_mob else 35))
        
        # 📜 [भाग बी - लाइव ग्रिड लाइन्स फिक्स तालिका]: ९ कॉलम्स (मोबाइल पर दाएँ-बाएँ स्क्रॉल सहित)
        scroll = ScrollView(do_scroll_x=True, do_scroll_y=True)
        grid_table = GridLayout(cols=9, spacing=(1, 1), size_hint_x=None if is_mob else 1, size_hint_y=None, padding=(5, 5, 5, 6))
        grid_table.bind(minimum_height=grid_table.setter('height'))
        
        col_w_rat = [dp(110), dp(95), dp(95), dp(95), dp(95), dp(95), dp(95), dp(95), dp(95)] if is_mob else [105, 85, 85, 85, 85, 85, 85, 85, 85]
        if is_mob:
            grid_table.width = sum(col_w_rat)
        grid_table.cols_minimum = {i: col_w_rat[i] for i in range(9)}

        with grid_table.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            self.rt_bg = Rectangle(size=grid_table.size, pos=grid_table.pos)
        grid_table.bind(size=lambda ins, val: setattr(self.rt_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.rt_bg, 'pos', ins.pos))
        
        def make_ration_lbl(txt, bg_col, col_idx, is_bold=False, txt_col=(0,0,0,1)):
            lbl = Label(text=txt, color=txt_col, bold=is_bold, font_size=sp(11.5) if is_mob else 11, size_hint_x=None if is_mob else 1, width=col_w_rat[col_idx], size_hint_y=None, height=dp(38) if is_mob else 36, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(*bg_col)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl

        headers_ration = ['MONTH-YEAR', 'OPEN WHEAT', 'OPEN RICE', 'REC WHEAT', 'REC RICE', 'CONS WHEAT', 'CONS RICE', 'FINAL WHEAT', 'FINAL RICE']
        for i, h in enumerate(headers_ration): 
            grid_table.add_widget(make_ration_lbl(h, (0.05, 0.25, 0.45, 1), i, is_bold=True, txt_col=(1,1,1,1)))
        
        if os.path.exists(RATION_FILE):
            try:
                df_ledger = pd.read_excel(RATION_FILE, dtype=str)
                for idx, row in df_ledger.iterrows():
                    c_bg = (0.98, 0.97, 0.94, 1) if idx % 2 == 0 else (0.94, 0.95, 0.92, 1)
                    
                    grid_table.add_widget(make_ration_lbl(str(row.get('Month-Year','')), c_bg, 0))
                    grid_table.add_widget(make_ration_lbl(f"{float(row.get('Opening Wheat Stock',0) or 0):.2f} kg", c_bg, 1))
                    grid_table.add_widget(make_ration_lbl(f"{float(row.get('Opening Rice Stock',0) or 0):.2f} kg", c_bg, 2))
                    grid_table.add_widget(make_ration_lbl(f"+{float(row.get('Wheat Received',0) or 0):.2f} kg", c_bg, 3, is_bold=True, txt_col=(0, 0.5, 0, 1)))
                    grid_table.add_widget(make_ration_lbl(f"+{float(row.get('Rice Received',0) or 0):.2f} kg", c_bg, 4, is_bold=True, txt_col=(0, 0.5, 0, 1)))
                    grid_table.add_widget(make_ration_lbl(f"-{float(row.get('Wheat Consumed',0) or 0):.2f} kg", c_bg, 5, is_bold=True, txt_col=(0.75, 0, 0, 1)))
                    grid_table.add_widget(make_ration_lbl(f"-{float(row.get('Rice Consumed',0) or 0):.2f} kg", c_bg, 6, is_bold=True, txt_col=(0.75, 0, 0, 1)))
                    grid_table.add_widget(make_ration_lbl(f"{float(row.get('Final Wheat Stock',0) or 0):.2f} kg", c_bg, 7, is_bold=True, txt_col=(0, 0.3, 0.6, 1)))
                    grid_table.add_widget(make_ration_lbl(f"{float(row.get('Final Rice Stock',0) or 0):.2f} kg", c_bg, 8, is_bold=True, txt_col=(0, 0.3, 0.6, 1)))
            except Exception: pass
            
        scroll.add_widget(grid_table); self.mdm_sub_box.add_widget(scroll)

    # 💾 ✨ [सुधार 3]: 100% वर्किंग लाइव राशन डेटा राइटिंग इंजन (Windows + Android क्रॉस-प्लेटफ़ॉर्म)
    def action_process_and_save_ration_stock(self, instance):
        import os
        RATION_FILE = 'MDM_Ration_Stock_Database.xlsx'
        try:
            m_p = self.r_month.text.strip()
            y_p = self.r_year.text.strip()
            full_period = f"{m_p}-{y_p}"
            
            op_w = float(self.r_op_wheat.text.strip()) if self.r_op_wheat.text.strip() else 0.0
            op_r = float(self.r_op_rice.text.strip()) if self.r_op_rice.text.strip() else 0.0
            rc_w = float(self.r_rec_wheat.text.strip()) if self.r_rec_wheat.text.strip() else 0.0
            rc_r = float(self.r_rec_rice.text.strip()) if self.r_rec_rice.text.strip() else 0.0
            cn_w = float(self.r_con_wheat.text.strip()) if self.r_con_wheat.text.strip() else 0.0
            cn_r = float(self.r_con_rice.text.strip()) if self.r_con_rice.text.strip() else 0.0
            
            final_w = round((op_w + rc_w) - cn_w, 2)
            final_r = round((op_r + rc_r) - cn_r, 2)
            
            new_row = {
                'Month-Year': full_period, 'Opening Wheat Stock': op_w, 'Opening Rice Stock': op_r, 
                'Wheat Received': rc_w, 'Rice Received': rc_r, 'Wheat Consumed': cn_w, 'Rice Consumed': cn_r, 
                'Final Wheat Stock': final_w, 'Final Rice Stock': final_r
            }
            new_df = pd.DataFrame([new_row])
            
            if not os.path.exists(RATION_FILE): 
                new_df.to_excel(RATION_FILE, index=False)
            else:
                old_df = pd.read_excel(RATION_FILE, dtype=str)
                kept_rows = []
                for _, r_old in old_df.iterrows():
                    if str(r_old.get('Month-Year', '')).strip().lower() != full_period.lower():
                        kept_rows.append(dict(r_old))
                cleaned_old = pd.DataFrame(kept_rows, columns=old_df.columns)
                pd.concat([cleaned_old, new_df], ignore_index=True).to_excel(RATION_FILE, index=False)
                
            self.popup('Success', f'Ration stock record locked safely for {full_period}!')
            self.load_mdm_ration_stock_ui()
        except Exception as e: 
            self.popup('Error', f"Ration Storage Blocked: {str(e)}")

    def load_staff_view(self):
        self.content_area.clear_widgets()
        self.current_view = 'staff_registration'
        is_mob = (kivy_platform != 'win')
        from kivy.uix.widget import Widget

        with self.content_area.canvas.before:
            Color(0.96, 0.96, 0.86, 1)
            self.s_bg = Rectangle(size=self.content_area.size, pos=self.content_area.pos)
        self.content_area.bind(size=lambda ins, val: setattr(self.s_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.s_bg, 'pos', ins.pos))

        self.content_area.add_widget(Label(text='STAFF DETAIL', font_size=sp(18) if is_mob else 26, bold=True, color=(0, 0, 0, 1), size_hint_y=None, height=dp(36) if is_mob else 45, halign='center'))

        # मुख्य पेज स्क्रॉल (SMC और Cook Module की तरह)
        main_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        staff_main_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(10) if is_mob else 12, padding=dp(6) if is_mob else 10)
        staff_main_layout.bind(minimum_height=staff_main_layout.setter('height'))

        self.staff_fields_list = [
            'S NO', 'EHRMS ID', "TEACHER'S NAME", 'DESIGNATION',
            "FATHER/HUSBAND'S NAME", "MOTHER'S NAME", 'GENDER (MALE/FEMALE)',
            'DATE OF BIRTH', 'DATE OF BIRTH (IN WORDS)', 'AADHAR NUMBER',
            'MOBILE NUMBER', 'EMAIL ID', 'ADDRESS', 'QUALIFICATION',
            'FIRST JOINING DATE', 'CURRENT SCHOOL JOINING DATE'
        ]
        self.staff_fields = {}
        self.staff_master_tabs = []

        # फ़ॉर्म ग्रिड (बिना अंदरूनी स्क्रॉल के, पूरी ऊँचाई के साथ)
        form_grid = GridLayout(
            cols=1 if is_mob else 2,
            spacing=(dp(8), dp(8)) if is_mob else (16, 8),
            size_hint=(1, None) if is_mob else (0.74, None),
            padding=4
        )
        form_grid.bind(minimum_height=form_grid.setter('height'))

        for f in self.staff_fields_list:
            box = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(44) if is_mob else 38, spacing=dp(8) if is_mob else 8)

            lbl = Label(text=f, size_hint_x=0.42 if is_mob else 0.42, color=(0.1, 0.3, 0.1, 1), font_size=sp(12) if is_mob else 12, bold=True, halign='left', valign='middle')
            lbl.bind(size=lbl.setter('text_size'))
            box.add_widget(lbl)

            if f == 'GENDER (MALE/FEMALE)':
                spin = CustomSpinner(text='Male', values=('Male', 'Female', 'Other'), size_hint_x=0.58 if is_mob else 0.58)
                self.staff_fields[f] = spin
                box.add_widget(spin)
                self.staff_master_tabs.append(spin)

            elif f == 'DESIGNATION':
                spin_des = CustomSpinner(
                    text='SELECT DESIGNATION',
                    values=('HEAD MASTER', 'ASSISTANT TEACHER', 'SHIKSHAMITRA'),
                    size_hint_x=0.58 if is_mob else 0.58,
                    background_color=(0.15, 0.15, 0.15, 1),
                    color=(1, 1, 1, 1),
                    bold=True
                )
                self.staff_fields[f] = spin_des
                box.add_widget(spin_des)
                self.staff_master_tabs.append(spin_des)

            else:
                limit, only_dig = None, False
                if f in ['S NO', 'EHRMS ID']: only_dig = True
                elif f == 'AADHAR NUMBER': limit = 12; only_dig = True
                elif f == 'MOBILE NUMBER': limit = 10; only_dig = True

                if 'DATE' in f and 'WORDS' not in f:
                    db_box = BoxLayout(orientation='horizontal', size_hint_x=0.58 if is_mob else 0.58, spacing=4)
                    txt = CustomText(multiline=False, hint_text='DD-MM-YYYY', size_hint_x=0.78 if is_mob else 0.80)
                    if f == 'DATE OF BIRTH':
                        def auto_staff_words(instance, value):
                            clean = value.replace('-', '').replace('/', '').strip()
                            if len(clean) == 8:
                                self.staff_fields['DATE OF BIRTH (IN WORDS)'].text = date_to_words_eng(clean)
                        txt.bind(text=auto_staff_words)

                    btn_cal = Button(text='📅', size_hint_x=0.22 if is_mob else 0.20, background_color=(0.1, 0.5, 0.3, 1))
                    btn_cal.bind(on_press=lambda instance, target=txt: self.open_staff_calendar_popup(target))
                    db_box.add_widget(txt); db_box.add_widget(btn_cal)
                    self.staff_fields[f] = txt
                    self.staff_master_tabs.append(txt)
                    box.add_widget(db_box)
                else:
                    read_only_mode = True if 'WORDS' in f else False
                    txt = CustomText(max_chars=limit, only_digits=only_dig, multiline=False, size_hint_x=0.58 if is_mob else 0.58, readonly=read_only_mode)
                    self.staff_fields[f] = txt
                    self.staff_master_tabs.append(txt)
                    box.add_widget(txt)
            form_grid.add_widget(box)

        # 📸 फ़ोटो पैनल (SMC और Cook Module जैसा)
        if is_mob:
            photo_panel = BoxLayout(orientation='horizontal', size_hint=(1, None), height=dp(145), padding=(dp(8), dp(6)), spacing=dp(12))
            with photo_panel.canvas.before:
                Color(0.98, 0.92, 0.74, 1)
                self.p_rect = Rectangle(size=photo_panel.size, pos=photo_panel.pos)
            photo_panel.bind(size=lambda ins, val: setattr(self.p_rect, 'size', ins.size), pos=lambda ins, val: setattr(self.p_rect, 'pos', ins.pos))

            self.staff_photo = Image(source='', size_hint=(None, None), size=(dp(110), dp(132)), allow_stretch=True, keep_ratio=False)
            photo_panel.add_widget(self.staff_photo)

            right_stf_box = BoxLayout(orientation='vertical', spacing=dp(8), padding=(0, dp(4)))
            self.staff_photo_path = CustomText(text='', hint_text='Photo Path', multiline=False, size_hint_y=None, height=dp(38))
            right_stf_box.add_widget(self.staff_photo_path)
            self.staff_master_tabs.append(self.staff_photo_path)

            b_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(38), spacing=dp(8))
            btn_browse = CustomButton(text='GALLERY', size_hint_x=None, width=dp(95), background_color=(0.2, 0.2, 0.2, 1), bold=True)
            btn_browse.bind(on_press=self.browse_staff_photo_action)
            btn_cam = CustomButton(text='CAMERA', size_hint_x=None, width=dp(95), background_color=(0, 0.4, 0.6, 1), bold=True)
            btn_cam.bind(on_press=self.capture_staff_camera_action)
            b_box.add_widget(btn_browse); b_box.add_widget(btn_cam); right_stf_box.add_widget(b_box)
            right_stf_box.add_widget(BoxLayout())
            photo_panel.add_widget(right_stf_box)

            staff_main_layout.add_widget(photo_panel)
            staff_main_layout.add_widget(form_grid)
        else:
            top_row_pc = BoxLayout(orientation='horizontal', size_hint_y=None, height=415, spacing=12)
            photo_panel = BoxLayout(orientation='vertical', size_hint=(0.26, 1), padding=(10, 5, 10, 10), spacing=10)
            with photo_panel.canvas.before:
                Color(0.98, 0.92, 0.74, 1)
                self.p_rect = Rectangle(size=photo_panel.size, pos=photo_panel.pos)
            photo_panel.bind(size=lambda ins, val: setattr(self.p_rect, 'size', ins.size), pos=lambda ins, val: setattr(self.p_rect, 'pos', ins.pos))

            self.staff_photo = Image(source='', size_hint=(None, None), size=(155, 175), pos_hint={'center_x': 0.5})
            photo_panel.add_widget(self.staff_photo)

            self.staff_photo_path = CustomText(text='', hint_text='Photo Path', multiline=False, size_hint_y=None, height=36)
            photo_panel.add_widget(self.staff_photo_path)
            self.staff_master_tabs.append(self.staff_photo_path)

            b_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=38, spacing=5)
            btn_browse = CustomButton(text='BROWSE', font_size=11, background_color=(0.2, 0.2, 0.2, 1), bold=True)
            btn_browse.bind(on_press=self.browse_staff_photo_action)
            btn_cam = CustomButton(text='CAMERA', font_size=11, background_color=(0, 0.4, 0.6, 1), bold=True)
            btn_cam.bind(on_press=self.capture_staff_camera_action)
            b_box.add_widget(btn_browse); b_box.add_widget(btn_cam); photo_panel.add_widget(b_box)
            photo_panel.add_widget(BoxLayout())

            top_row_pc.add_widget(form_grid)
            top_row_pc.add_widget(photo_panel)
            staff_main_layout.add_widget(top_row_pc)

        # --- 🛠️ कंट्रोल बटन पैनल (CLOSE और DELETE हटाकर 7 साफ़ बटन्स) ---
        al = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 46, spacing=8, padding=(0, 4, 0, 0))
        if is_mob:
            al.size_hint_x = None
            al.bind(minimum_width=al.setter('width'))

        def _make_stf_btn(txt_s, bg_c, mob_w):
            b = CustomButton(
                text=txt_s,
                background_normal='',
                background_color=bg_c,
                bold=True,
                font_size=sp(11.5) if is_mob else 11.5,
                halign='center',
                valign='middle',
                size_hint_x=None if is_mob else 1,
                width=mob_w
            )
            b.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(6), ins.height - dp(4))))
            return b

        self.btn_save_stf = _make_stf_btn('ADD / SAVE', (0.75, 0.1, 0.1, 1), dp(115))
        self.btn_save_stf.bind(on_press=self.save_staff_data)

        self.btn_reset_stf = _make_stf_btn('RESET', (0.05, 0.55, 0.2, 1), dp(100))
        self.btn_reset_stf.bind(on_press=self.reset_staff_fields_action)

        self.btn_search_stf = _make_stf_btn('SEARCH', (0.55, 0.08, 0.55, 1), dp(110))
        self.btn_search_stf.bind(on_press=self.search_staff_data_action)
        
        self.btn_update_stf = _make_stf_btn('UPDATE', (0.1, 0.4, 0.65, 1), dp(110))
        self.btn_update_stf.bind(on_press=self.save_staff_data)

        self.btn_print_stf = _make_stf_btn('PRINT BIODATA', (0.1, 0.35, 0.15, 1), dp(125))
        self.btn_print_stf.bind(on_press=self.generate_staff_form_pdf)

        self.btn_print_all_stf = _make_stf_btn('PRINT ALL STAFF', (0.85, 0.45, 0.0, 1), dp(135))
        self.btn_print_all_stf.bind(on_press=self.generate_all_staff_register_pdf)

        self.btn_id_stf = _make_stf_btn('ID CARDS', (0.08, 0.42, 0.78, 1), dp(115))
        self.btn_id_stf.bind(on_press=lambda x: self.generate_role_id_cards_pdf('staff'))

        active_stf_btns = [
            self.btn_save_stf, self.btn_reset_stf, self.btn_search_stf,
            self.btn_update_stf, self.btn_print_stf, self.btn_print_all_stf, self.btn_id_stf
        ]
        for b_stf in active_stf_btns:
            al.add_widget(b_stf)

        if is_mob:
            stf_btn_scroll = ScrollView(size_hint=(1, None), height=dp(52), do_scroll_x=True, do_scroll_y=False)
            stf_btn_scroll.add_widget(al)
            staff_main_layout.add_widget(stf_btn_scroll)
        else:
            staff_main_layout.add_widget(al)

        staff_main_layout.add_widget(Widget(size_hint_y=None, height=dp(8)))
        lbl_stf_list = Label(
            text='LIVE REGISTERED STAFF LIST (Tap Any Row to Edit / Print)',
            font_size=sp(13) if is_mob else 13,
            bold=True,
            color=(0.05, 0.25, 0.45, 1),
            size_hint_y=None,
            height=dp(26) if is_mob else 24,
            halign='left'
        )
        lbl_stf_list.bind(size=lbl_stf_list.setter('text_size'))
        staff_main_layout.add_widget(lbl_stf_list)

        self.staff_list_box = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(250) if is_mob else 220)
        staff_main_layout.add_widget(self.staff_list_box)

        main_scroll.add_widget(staff_main_layout)
        self.content_area.add_widget(main_scroll)

        self.refresh_staff_list_grid()

        self.staff_master_tabs = self.staff_master_tabs + active_stf_btns
        self.staff_tab_index = 0

    def open_staff_calendar_popup(self, target_input):
        is_mob = (kivy_platform != 'win')
        pl = BoxLayout(orientation='vertical', padding=dp(10) if is_mob else 10, spacing=dp(8) if is_mob else 10)
        selectors = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(44) if is_mob else 40, spacing=dp(6) if is_mob else 5)
        month_spin = Spinner(text='January', values=('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'), font_size=sp(14) if is_mob else 14)
        year_spin = Spinner(text='1990', values=[str(x) for x in range(1950, 2030)], font_size=sp(14) if is_mob else 14)
        selectors.add_widget(month_spin); selectors.add_widget(year_spin); pl.add_widget(selectors)
        grid = GridLayout(cols=7, spacing=dp(5) if is_mob else 5)
        pop = Popup(title='Select Date', content=pl, size_hint=(0.94, 0.72) if is_mob else (0.6, 0.65))
        m_dict = {'January':'01','February':'02','March':'03','April':'04','May':'05','June':'06','July':'07','August':'08','September':'09','October':'10','November':'11','December':'12'}
        for d in range(1, 32):
            btn_d = Button(text=str(d), background_color=(0.05, 0.45, 0.2, 1), bold=True, font_size=sp(14) if is_mob else 14)
            def select_staff_date(ins, day_num=d):
                m_code = m_dict[month_spin.text]; target_input.text = f"{day_num:02d}-{m_code}-{year_spin.text}"; pop.dismiss()
            btn_d.bind(on_press=select_staff_date); grid.add_widget(btn_d)
        pl.add_widget(grid)
        btn_close = Button(text='CLOSE', size_hint_y=None, height=dp(44) if is_mob else 40, background_color=(0.7,0,0,1), bold=True, font_size=sp(14) if is_mob else 14)
        btn_close.bind(on_press=pop.dismiss); pl.add_widget(btn_close); pop.open()

    def _get_staff_photo_filename(self):
        ehrms_val = self.staff_fields['EHRMS ID'].text.strip().replace('.0', '') if 'EHRMS ID' in self.staff_fields else ''
        t_nm = self.staff_fields["TEACHER'S NAME"].text.strip().replace(' ', '_') if "TEACHER'S NAME" in self.staff_fields else ''
        clean_nm = ''.join(c for c in t_nm if c.isalnum() or c == '_')
        if ehrms_val:
            return f"{ehrms_val}.jpg"
        elif clean_nm:
            return f"Staff_{clean_nm}.jpg"
        return "staff_temp.jpg"

    def browse_staff_photo_action(self, instance):
        def on_staff_photo_picked(fp):
            if fp and os.path.exists(fp):
                fname = self._get_staff_photo_filename()
                dest_p = os.path.abspath(os.path.join(STAFF_PHOTO_DIR, fname))
                comp_p = compress_image_under_30kb(fp, dest_p, max_kb=28)
                self.selected_staff_photo_path = comp_p
                self.staff_photo_path.text = fname
                self.staff_photo.source = comp_p
                self.staff_photo.reload()

        select_file_cross_platform(
            "Select Staff Photo",
            [("Images", "*.png *.jpg *.jpeg *.bmp")],
            on_staff_photo_picked
        )

    def capture_staff_camera_action(self, instance):
        fname = self._get_staff_photo_filename()
        dest_path = os.path.abspath(os.path.join(STAFF_PHOTO_DIR, fname))

        if kivy_platform == 'win':
            try:
                import cv2
                cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                ret, frame = cap.read()
                cap.release()
                if ret:
                    raw_tmp = dest_path + ".win_raw.jpg"
                    cv2.imwrite(raw_tmp, frame)
                    def _after_stf_crop(comp_p):
                        if os.path.exists(raw_tmp):
                            try:
                                os.remove(raw_tmp)
                            except Exception:
                                pass
                        self.selected_staff_photo_path = comp_p
                        self.staff_photo_path.text = fname
                        self.staff_photo.source = comp_p
                        self.staff_photo.reload()
                        self.popup('Camera', f'Cropped Staff Photo (<30KB) saved as {fname}!')
                    open_passport_crop_popup(raw_tmp, dest_path, _after_stf_crop)
                else:
                    self.popup('Camera Error', 'Could not access active webcam!')
            except Exception as e:
                self.popup('Error', str(e))
        else:
            def on_stf_cam_ok(fp):
                self.selected_staff_photo_path = fp
                self.staff_photo_path.text = os.path.basename(fp)
                self.staff_photo.source = fp
                self.staff_photo.reload()
                self.popup('Camera', f'Staff Photo saved as {os.path.basename(fp)}!')

            capture_mobile_camera_safe(dest_path, on_stf_cam_ok, self.popup)

    def reset_staff_fields_action(self, instance):
        for k, v in self.staff_fields.items():
            if not isinstance(v, Spinner): v.text = ''
        self.staff_photo_path.text = ''
        self.staff_photo.source = ''

    def save_staff_data(self, instance):
        import shutil
        import os
        
        stf_file = 'Staff_Database.xlsx'
        ehrms_id_val = self.staff_fields['EHRMS ID'].text.strip()
        teacher_name_val = self.staff_fields["TEACHER'S NAME"].text.strip()
        
        if not ehrms_id_val:
            self.popup('Validation Error', 'Error: EHRMS ID cannot be blank!'); return
        if not teacher_name_val:
            self.popup('Validation Error', 'Error: Teacher Name cannot be blank!'); return
            
        current_staff_data = {k: str(v.text.strip()) for k, v in self.staff_fields.items()}
        
        ordered_columns = [
            'S NO', 'EHRMS ID', "TEACHER'S NAME", 
            'DESIGNATION',
            "FATHER/HUSBAND'S NAME", "MOTHER'S NAME", 'GENDER (MALE/FEMALE)',
            'DATE OF BIRTH', 'DATE OF BIRTH (IN WORDS)', 'AADHAR NUMBER', 'MOBILE NUMBER',
            'EMAIL ID', 'ADDRESS', 'QUALIFICATION', 'FIRST JOINING DATE', 
            'CURRENT SCHOOL JOINING DATE', 'PHOTO_PATH'
        ]
        
        try:
            photo_src = getattr(self, 'selected_staff_photo_path', None)
            if photo_src and os.path.exists(photo_src):
                _, ext = os.path.splitext(photo_src)
                dest_p = os.path.join(STAFF_PHOTO_DIR, f"{ehrms_id_val}{ext}")
                if os.path.abspath(photo_src) != os.path.abspath(dest_p):
                    shutil.copy(photo_src, dest_p)
                current_staff_data['PHOTO_PATH'] = dest_p
                self.selected_staff_photo_path = None
            else:
                if os.path.exists(stf_file):
                    old_df = pd.read_excel(stf_file, dtype=str)
                    clean_target = ehrms_id_val.replace('.0', '').strip().lower()
                    for _, r_old in old_df.iterrows():
                        if str(r_old.get('EHRMS ID', '')).strip().replace('.0', '').lower() == clean_target:
                            old_p = str(r_old.get('PHOTO_PATH', '')).strip()
                            if old_p and old_p.lower() != 'nan':
                                current_staff_data['PHOTO_PATH'] = old_p

            clean_target_id = str(ehrms_id_val).replace('.0', '').strip().lower()
            existing_rows = []
            updated_flag = False

            if os.path.exists(stf_file):
                old_df = pd.read_excel(stf_file, dtype=str)
                for idx, r_old in old_df.iterrows():
                    row_dict = {col: str(r_old.get(col, '')).strip().replace('.0', '').replace('nan', '') for col in ordered_columns}
                    row_ehrms = row_dict.get('EHRMS ID', '').lower()
                    if row_ehrms == clean_target_id or (hasattr(self, 'current_loaded_staff_index') and self.current_loaded_staff_index == idx):
                        if not updated_flag:
                            full_new = {col: current_staff_data.get(col, '') for col in ordered_columns}
                            existing_rows.append(full_new)
                            updated_flag = True
                    else:
                        if row_ehrms:
                            existing_rows.append(row_dict)

            if not updated_flag:
                full_new = {col: current_staff_data.get(col, '') for col in ordered_columns}
                existing_rows.append(full_new)

            final_ordered_df = pd.DataFrame(existing_rows, columns=ordered_columns)
            final_ordered_df.to_excel(stf_file, index=False)
            self.current_loaded_staff_index = None

            msg = f'Staff Profile (ID: {ehrms_id_val}) Updated Successfully!' if updated_flag else 'New Staff Profile Registered Successfully!'
            self.popup('System Message', msg)
            self.reset_staff_fields_action(None)
            self.refresh_staff_list_grid()
            return

        except Exception as e: 
            self.popup('Error', f"Saving Staff System Failed: {str(e)}")
    
    def _find_staff_photo_path(self, ehrms_id_str, saved_photo_path="", teacher_name=""):
        clean_id = str(ehrms_id_str).replace('.0', '').strip()
        no_zero_id = clean_id.lstrip('0') or '0' if clean_id else ''
        clean_nm = ''.join(c for c in str(teacher_name).strip().replace(' ', '_') if c.isalnum() or c == '_')

        if saved_photo_path and 'resolve_local_photo_path' in globals():
            res = resolve_local_photo_path(saved_photo_path, 'staff_photos')
            if res and os.path.exists(res):
                return res

        if saved_photo_path and os.path.exists(str(saved_photo_path).strip()):
            return os.path.abspath(str(saved_photo_path).strip())

        candidate_names = [x for x in dict.fromkeys([clean_id, no_zero_id, f"Staff_{clean_nm}" if clean_nm else ""]) if x]
        for folder in [STAFF_PHOTO_DIR, 'staff_photos', 'Staff_Photos', os.getcwd()]:
            if not os.path.exists(folder):
                continue
            for c_name in candidate_names:
                for ext in ['.jpg', '.jpeg', '.png', '.bmp', '.JPG', '.JPEG', '.PNG']:
                    p_try = os.path.join(folder, f"{c_name}{ext}")
                    if os.path.exists(p_try):
                        return os.path.abspath(p_try)
        return ""

    # 📊 [LIVE STAFF LIST GRID - SMC STYLE WITH PHOTO LOCK]
    def refresh_staff_list_grid(self):
        if not hasattr(self, 'staff_list_box'):
            return
        self.staff_list_box.clear_widgets()
        stf_file = 'Staff_Database.xlsx'
        is_mob = (kivy_platform != 'win')

        try:
            from kivy.cache import Cache
            Cache.remove('kv.image')
            Cache.remove('kv.texture')
        except Exception:
            pass

        table_scroll = ScrollView(size_hint=(1, 1), do_scroll_x=True, do_scroll_y=True)
        grid_table = GridLayout(cols=8, spacing=(1, 1), size_hint_x=None, size_hint_y=None, padding=2)
        grid_table.bind(minimum_height=grid_table.setter('height'))

        col_w = [dp(48), dp(95), dp(155), dp(135), dp(145), dp(105), dp(72), dp(60)] if is_mob else [55, 110, 200, 165, 200, 140, 95, 80]
        grid_table.width = sum(col_w)
        for i, w_slot in enumerate(col_w):
            grid_table.cols_minimum[i] = w_slot

        with grid_table.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            grid_table.rect = Rectangle(size=grid_table.size, pos=grid_table.pos)
        grid_table.bind(size=lambda ins, val: setattr(grid_table.rect, 'size', ins.size), pos=lambda ins, val: setattr(grid_table.rect, 'pos', ins.pos))

        def make_hdr_cell(txt, col_idx):
            lbl = Label(text=txt, color=(1, 1, 1, 1), bold=True, font_size=sp(11.5) if is_mob else 11, size_hint_x=None, width=col_w[col_idx], size_hint_y=None, height=dp(38) if is_mob else 34, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(0.05, 0.25, 0.45, 1)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl

        hdrs = ['S.No', 'EHRMS ID', "Teacher's Name", 'Designation', "Father/Husband Name", 'Mobile No.', 'Photo', 'Action']
        for i, h in enumerate(hdrs):
            grid_table.add_widget(make_hdr_cell(h, i))

        def _load_staff_row_to_form(row_d, r_idx_val):
            self.current_loaded_staff_index = r_idx_val
            for f in self.staff_fields_list:
                if f in self.staff_fields:
                    v = str(row_d.get(f, '')).replace('.0', '').strip()
                    self.staff_fields[f].text = '' if v.lower() in ['nan', 'none'] else v

            e_id = str(row_d.get('EHRMS ID', '')).replace('.0', '').strip()
            t_nm = str(row_d.get("TEACHER'S NAME", '')).strip()
            p_found = self._find_staff_photo_path(e_id, row_d.get('PHOTO_PATH', ''), t_nm)

            if p_found:
                self.selected_staff_photo_path = p_found
                self.staff_photo.source = p_found
                self.staff_photo.reload()
                self.staff_photo_path.text = os.path.basename(p_found)
            else:
                self.selected_staff_photo_path = None
                self.staff_photo.source = ''
                self.staff_photo_path.text = ''

        def make_clickable_cell(txt, bg_c, col_idx, row_dict, r_i, is_bold=False):
            btn = Button(
                text=txt, color=(0, 0, 0, 1), bold=is_bold, font_size=sp(12) if is_mob else 11.5,
                size_hint_x=None, width=col_w[col_idx], size_hint_y=None, height=dp(84) if is_mob else 76,
                background_normal='', background_down='',
                halign='center' if col_idx == 0 else 'left', valign='middle'
            )
            btn.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - 14, ins.height)))
            with btn.canvas.before:
                Color(*bg_c)
                btn.rect = Rectangle(size=btn.size, pos=btn.pos)
            btn.bind(size=lambda ins, val: setattr(btn.rect, 'size', ins.size), pos=lambda ins, val: setattr(btn.rect, 'pos', ins.pos))
            btn.bind(on_press=lambda x: _load_staff_row_to_form(row_dict, r_i))
            return btn

        def _delete_staff_row(target_ehrms):
            try:
                df_old = pd.read_excel(stf_file, dtype=str)
                kept = [dict(r_o) for _, r_o in df_old.iterrows() if str(r_o.get('EHRMS ID', '')).replace('.0', '').strip() != str(target_ehrms).strip()]
                pd.DataFrame(kept, columns=df_old.columns).to_excel(stf_file, index=False)
                self.popup('Deleted', f'Staff EHRMS ID {target_ehrms} deleted!')
                self.reset_staff_fields_action(None)
                self.refresh_staff_list_grid()
            except Exception as ex:
                self.popup('Error', str(ex))

        if os.path.exists(stf_file):
            try:
                df_s = pd.read_excel(stf_file, dtype=str)
                for idx, row_s in df_s.iterrows():
                    r_dict = {k: ('' if str(v).strip().lower() in ['nan', 'none'] else str(v).strip()) for k, v in dict(row_s).items()}
                    if not r_dict.get("TEACHER'S NAME"):
                        continue
                    c_bg = (0.98, 0.98, 0.98, 1) if idx % 2 == 0 else (0.92, 0.94, 0.96, 1)
                    sno_v = r_dict.get('S NO', str(idx + 1)).split('.')[0]
                    ehrms_v = r_dict.get('EHRMS ID', '').split('.')[0]
                    mob_v = r_dict.get('MOBILE NUMBER', '').split('.')[0]

                    grid_table.add_widget(make_clickable_cell(sno_v, c_bg, 0, r_dict, idx, is_bold=True))
                    grid_table.add_widget(make_clickable_cell(ehrms_v, c_bg, 1, r_dict, idx, is_bold=True))
                    grid_table.add_widget(make_clickable_cell(r_dict.get("TEACHER'S NAME", ''), c_bg, 2, r_dict, idx, is_bold=True))
                    grid_table.add_widget(make_clickable_cell(r_dict.get('DESIGNATION', ''), c_bg, 3, r_dict, idx))
                    grid_table.add_widget(make_clickable_cell(r_dict.get("FATHER/HUSBAND'S NAME", ''), c_bg, 4, r_dict, idx))
                    grid_table.add_widget(make_clickable_cell(mob_v, c_bg, 5, r_dict, idx))

                    photo_cell = BoxLayout(size_hint_x=None, width=col_w[6], size_hint_y=None, height=dp(84) if is_mob else 76, padding=dp(3))
                    with photo_cell.canvas.before:
                        Color(*c_bg)
                        photo_cell.rect = Rectangle(size=photo_cell.size, pos=photo_cell.pos)
                    photo_cell.bind(size=lambda ins, val: setattr(photo_cell.rect, 'size', ins.size), pos=lambda ins, val: setattr(photo_cell.rect, 'pos', ins.pos))

                    p_pth = self._find_staff_photo_path(ehrms_v, r_dict.get('PHOTO_PATH', ''), r_dict.get("TEACHER'S NAME", ''))

                    if p_pth:
                        im_w = Image(source=p_pth, allow_stretch=True, keep_ratio=False, nocache=True)
                        im_w.reload()
                        photo_cell.add_widget(im_w)
                    else:
                        photo_cell.add_widget(Label(text='No Pic', color=(0.4, 0.4, 0.4, 1), font_size=sp(10) if is_mob else 10))
                    grid_table.add_widget(photo_cell)

                    btn_cell = BoxLayout(size_hint_x=None, width=col_w[7], size_hint_y=None, height=dp(84) if is_mob else 76, padding=dp(6))
                    with btn_cell.canvas.before:
                        Color(*c_bg)
                        btn_cell.rect = Rectangle(size=btn_cell.size, pos=btn_cell.pos)
                    btn_cell.bind(size=lambda ins, val: setattr(btn_cell.rect, 'size', ins.size), pos=lambda ins, val: setattr(btn_cell.rect, 'pos', ins.pos))

                    btn_del = Button(text='DEL', background_color=(0.75, 0.1, 0.1, 1), font_size=sp(13) if is_mob else 11, bold=True)
                    btn_del.bind(on_press=lambda inst, eid=ehrms_v: _delete_staff_row(eid))
                    btn_cell.add_widget(btn_del)
                    grid_table.add_widget(btn_cell)
            except Exception as stf_err:
                print("Staff Grid Load Error:", str(stf_err))

        table_scroll.add_widget(grid_table)
        self.staff_list_box.add_widget(table_scroll)

    def search_staff_data_action(self, instance):
        from kivy.core.window import Window
        from kivy.clock import Clock
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.textinput import TextInput
        from kivy.uix.button import Button
        from kivy.uix.label import Label
        from kivy.uix.popup import Popup
        import os

        is_mob = (kivy_platform != 'win')

        pl = BoxLayout(orientation='vertical', padding=(dp(15), dp(12)) if is_mob else (22, 12, 22, 12), spacing=dp(12) if is_mob else 12)
        heading_label = Label(text="Enter Teacher's Name or EHRMS ID:", color=(1, 1, 1, 1), bold=True, font_size=sp(14) if is_mob else 13, size_hint_y=None, height=dp(28) if is_mob else 22)
        pl.add_widget(heading_label)
        
        s_in = TextInput(multiline=False, size_hint_y=None, height=dp(44) if is_mob else 34, halign='center', font_size=sp(15) if is_mob else 14, background_color=(0.95, 0.95, 0.95, 1), padding=[dp(8), dp(8)] if is_mob else (6, 6, 6, 6))
        pl.add_widget(s_in)
        
        b_box = BoxLayout(spacing=dp(15) if is_mob else 15, size_hint_y=None, height=dp(44) if is_mob else 34)
        btn_f = Button(text='FIND', background_color=(0, 0.5, 0.1, 1), bold=True, font_size=sp(14) if is_mob else 14)
        btn_c = Button(text='CANCEL', background_color=(0.6, 0.1, 0.1, 1), bold=True, font_size=sp(14) if is_mob else 14)
        b_box.add_widget(btn_f); b_box.add_widget(btn_c); pl.add_widget(b_box)
        
        if is_mob:
            pop = Popup(title='Search Staff Database Terminal', content=pl, size_hint=(0.94, 0.42), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        else:
            pop = Popup(title='Search Staff Database Terminal', content=pl, size_hint=(None, None), size=(500, 200), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        
        def close_popup_and_clean_hook(ins):
            try: Window.unbind(on_key_down=keyboard_hook)
            except: pass
            pop.dismiss()
            
        btn_c.bind(on_press=close_popup_and_clean_hook)
        
        def find_staff_logic():
            q = s_in.text.strip().lower()
            stf_file = 'Staff_Database.xlsx'
            if not q:
                self.popup('Alert', 'Please enter a search query!'); return
            if not os.path.exists(stf_file):
                self.popup('File Error', f'Database file ({stf_file}) not found!'); return
                
            try:
                df = pd.read_excel(stf_file, dtype=str)
                matched_row = None
                matched_idx = None

                for r_idx, r_item in df.iterrows():
                    t_name = str(r_item.get("TEACHER'S NAME", '')).strip().lower()
                    e_id = str(r_item.get('EHRMS ID', '')).strip().replace('.0', '').lower()
                    if t_name == q or e_id == q.replace('.0', ''):
                        matched_row = r_item
                        matched_idx = r_idx
                        break
                    
                if matched_row is not None:
                    self.current_loaded_staff_index = matched_idx
                    row = matched_row
                    
                    for f in self.staff_fields_list:
                        if f in df.columns and f in self.staff_fields:
                            val = row.get(f, '')
                            self.staff_fields[f].text = str(val).replace('.0', '').strip() if pd.notna(val) and str(val).lower() != 'nan' else ""
                                
                    ehrms_id_loaded = str(row.get('EHRMS ID', '')).strip().replace('.0', '')
                    photo_found = False
                    
                    for ext in ['.jpg', '.jpeg', '.png', '.bmp']:
                        potential_p = os.path.join(STAFF_PHOTO_DIR, f"{ehrms_id_loaded}{ext}")
                        if os.path.exists(potential_p):
                            self.staff_photo.source = potential_p
                            self.staff_photo.reload()
                            if hasattr(self, 'staff_photo_path'):
                                self.staff_photo_path.text = f"{ehrms_id_loaded}{ext}"
                            photo_found = True; break
                            
                    if not photo_found and 'PHOTO_PATH' in df.columns and pd.notna(row.get('PHOTO_PATH')):
                        old_p = str(row.get('PHOTO_PATH', '')).strip()
                        if os.path.exists(old_p) and old_p.lower() != 'nan':
                            self.staff_photo.source = old_p; self.staff_photo.reload()
                            if hasattr(self, 'staff_photo_path'): self.staff_photo_path.text = os.path.basename(old_p)
                            photo_found = True
                            
                    if not photo_found:
                        self.staff_photo.source = get_exe_safe_path("logo.png") if os.path.exists(get_exe_safe_path("logo.png")) else ''
                        self.staff_photo.reload()
                        if hasattr(self, 'staff_photo_path'): self.staff_photo_path.text = ""
                        
                    close_popup_and_clean_hook(None)
                    self.popup('Success', f'Staff record and image loaded successfully!')
                else:
                    self.popup('Not Found', f'No staff found matching "{s_in.text.strip()}"')
            except Exception as e:
                self.popup('Database Error', f'Error reading staff database: {str(e)}')

        btn_f.bind(on_press=lambda x: find_staff_logic())

        self.staff_popup_focus_index = 0
        focus_chain = [s_in, btn_f, btn_c]
        def update_button_colors():
            if self.staff_popup_focus_index == 0:
                s_in.focus = True; btn_f.background_color = (0, 0.5, 0.1, 1); btn_c.background_color = (0.6, 0.1, 0.1, 1)
            elif self.staff_popup_focus_index == 1:
                s_in.focus = False; btn_f.background_color = (0, 0.9, 0.2, 1); btn_c.background_color = (0.6, 0.1, 0.1, 1)
            elif self.staff_popup_focus_index == 2:
                s_in.focus = False; btn_f.background_color = (0, 0.5, 0.1, 1); btn_c.background_color = (1, 0, 0, 1)

        def keyboard_hook(window, key, scancode, codepoint, modifiers):
            if key == 13 or key == 271:
                if self.staff_popup_focus_index == 0 or self.staff_popup_focus_index == 1: find_staff_logic(); return True
                elif self.staff_popup_focus_index == 2: close_popup_and_clean_hook(None); return True
            elif key == 9:
                self.staff_popup_focus_index = (self.staff_popup_focus_index + 1) % 3
                update_button_colors(); return True
            return False

        Window.bind(on_key_down=keyboard_hook)
        Clock.schedule_once(lambda dt: [setattr(s_in, 'focus', True), update_button_colors()], 0.05)
        pop.open()

    def load_grant_details_view(self):
        self.content_area.clear_widgets()
        self.current_view = 'grant_details'
        is_mob = (kivy_platform != 'win')
        GRANT_FILE = 'School_Grant_Database.xlsx'
        from kivy.uix.widget import Widget
        from kivy.graphics import Color, Rectangle
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.label import Label
        from kivy.uix.button import Button
        import os
        
        last_final_balance = 0.00
        if os.path.exists(GRANT_FILE):
            try:
                df_b = pd.read_excel(GRANT_FILE, dtype=str)
                for _, r_b in df_b.iterrows():
                    val_fb = str(r_b.get('Final Balance', '')).strip()
                    if val_fb and val_fb.lower() != 'nan':
                        last_final_balance = float(val_fb)
            except Exception: pass
            
        form_grid = GridLayout(cols=2 if is_mob else 4, size_hint_y=None, height=dp(465) if is_mob else 280, spacing=dp(8) if is_mob else 12, padding=dp(6) if is_mob else 10)
        grant_master_tabs_list = []
        
        lbl_fs = sp(12.5) if is_mob else 13
        inp_h = dp(42) if is_mob else 36
        inp_fs = sp(14) if is_mob else 14

        form_grid.add_widget(Label(text='Grant Component / Head:', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.g_tx_type = CustomSpinner(text='Composite School Grant', values=('Composite School Grant', 'Library Grant', 'Sports & Physical Education', 'Self Defense Training', 'Balika Manch', 'SMC Training', 'Eco Club', 'TLM Grant', 'OoSC Grant', 'UDISE Grant', 'Annual Function Grant', 'PTM Grant', 'Others'), size_hint_y=None, height=inp_h)
        form_grid.add_widget(self.g_tx_type); grant_master_tabs_list.append(self.g_tx_type)
        
        form_grid.add_widget(Label(text='PFMS Component Code:', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.g_pfms_code = CustomSpinner(text='F.01.18 (Composite Grant)', values=('F.01.18 (Composite Grant)', 'F.01.19 (Library Grant)', 'F.01.20 (Sports Grant)', 'F.01.22 (Self Defense)', 'F.01.25 (Balika Manch)', 'F.01.23 (SMC Training)', 'F.01.27 (Eco Club)', 'F.01.15 (TLM Grant)', 'F.02.04 (OoSC Grant)', 'F.01.08 (UDISE Grant)', 'F.01.29 (Annual Function)', 'F.01.30 (PTM Grant)', 'General.Others'), size_hint_y=None, height=inp_h)
        form_grid.add_widget(self.g_pfms_code); grant_master_tabs_list.append(self.g_pfms_code)
        
        form_grid.add_widget(Label(text='Budget Received Date:', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        from datetime import datetime; current_date_str = datetime.now().strftime("%d-%m-%Y")
        self.g_rec_date = CustomText(text=current_date_str, multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, write_tab=False)
        form_grid.add_widget(self.g_rec_date); grant_master_tabs_list.append(self.g_rec_date)
        
        form_grid.add_widget(Label(text='Opening Balance (Rs):', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.g_open_bal = CustomText(text=f"{last_final_balance:.2f}", multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, write_tab=False)
        form_grid.add_widget(self.g_open_bal); grant_master_tabs_list.append(self.g_open_bal)
        
        form_grid.add_widget(Label(text='Budget Received (Rs):', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.g_rec_amt = CustomText(text='0.00', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, write_tab=False)
        form_grid.add_widget(self.g_rec_amt); grant_master_tabs_list.append(self.g_rec_amt)
        
        form_grid.add_widget(Label(text='Expenditure Amount (Rs):', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.g_exp_amt = CustomText(text='0.00', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, write_tab=False)
        form_grid.add_widget(self.g_exp_amt); grant_master_tabs_list.append(self.g_exp_amt)
        
        form_grid.add_widget(Label(text='Vendor / Firm Name:', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.g_vendor = CustomText(text='', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, hint_text="e.g. Balaji Traders", write_tab=False)
        form_grid.add_widget(self.g_vendor); grant_master_tabs_list.append(self.g_vendor)
        
        form_grid.add_widget(Label(text='Payment Done Via:', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.g_pay_mode = CustomSpinner(text='PFMS E-Payment', values=('PFMS E-Payment', 'Cheque Payment', 'Cash / Voucher'), size_hint_y=None, height=inp_h)
        form_grid.add_widget(self.g_pay_mode); grant_master_tabs_list.append(self.g_pay_mode)
        
        form_grid.add_widget(Label(text='Voucher / PFMS No:', color=(0,0,0,1), bold=True, font_size=lbl_fs))
        self.g_voucher = CustomText(text='', multiline=False, halign='center', size_hint_y=None, height=inp_h, font_size=inp_fs, hint_text="Enter C-No. / Voucher", write_tab=False)
        form_grid.add_widget(self.g_voucher); grant_master_tabs_list.append(self.g_voucher)
        self.content_area.add_widget(form_grid)
        
        self.content_area.add_widget(Widget(size_hint_y=None, height=dp(10) if is_mob else 8))
        
        btn_action_bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 35, spacing=dp(10) if is_mob else 15, padding=(dp(4), 0) if is_mob else (20, 0, 20, 0))
        if is_mob:
            btn_action_bar.size_hint_x = None
            btn_action_bar.bind(minimum_width=btn_action_bar.setter('width'))

        btn_print_m_grant = Button(text='MONTHLY GRANT', background_normal='', background_color=(0.1, 0.55, 0.4, 1), bold=True, font_size=sp(12) if is_mob else 12.5, size_hint_x=None if is_mob else 1, width=dp(165))
        btn_print_a_grant = Button(text='ANNUAL GRANT', background_normal='', background_color=(0.05, 0.35, 0.6, 1), bold=True, font_size=sp(12) if is_mob else 12.5, size_hint_x=None if is_mob else 1, width=dp(165))
        btn_save_grant = Button(text='LOCK & SAVE', background_normal='', background_color=(0.05, 0.55, 0.2, 1), bold=True, font_size=sp(12) if is_mob else 12.5, size_hint_x=None if is_mob else 1, width=dp(165))

        btn_print_m_grant.bind(on_press=lambda x: self.generate_grant_report_pdf(is_annual=False))
        btn_print_a_grant.bind(on_press=lambda x: self.generate_grant_report_pdf(is_annual=True))
        btn_save_grant.bind(on_press=self.action_process_and_save_grant_details)
        
        btn_action_bar.add_widget(btn_print_m_grant); grant_master_tabs_list.append(btn_print_m_grant)
        btn_action_bar.add_widget(btn_print_a_grant); grant_master_tabs_list.append(btn_print_a_grant)
        btn_action_bar.add_widget(btn_save_grant); grant_master_tabs_list.append(btn_save_grant)
        
        if is_mob:
            g_btn_scroll = ScrollView(size_hint=(1, None), height=dp(52), do_scroll_x=True, do_scroll_y=False)
            g_btn_scroll.add_widget(btn_action_bar)
            self.content_area.add_widget(g_btn_scroll)
        else:
            self.content_area.add_widget(btn_action_bar)
            
        self.content_area.add_widget(Widget(size_hint_y=None, height=dp(8) if is_mob else 20))
        
        def auto_sync_pfms_code(spinner, selected_text):
            self.refresh_grant_head_opening_balance(selected_text)
            mapping_dict = {
                'Composite School Grant': 'F.01.18 (Composite Grant)', 'Library Grant': 'F.01.19 (Library Grant)',
                'Sports & Physical Education': 'F.01.20 (Sports Grant)', 'Self Defense Training': 'F.01.22 (Self Defense)',
                'Balika Manch': 'F.01.25 (Balika Manch)', 'SMC Training': 'F.01.23 (SMC Training)',
                'Eco Club': 'F.01.27 (Eco Club)', 'TLM Grant': 'F.01.15 (TLM Grant)',
                'OoSC Grant': 'F.02.04 (OoSC Grant)', 'UDISE Grant': 'F.01.08 (UDISE Grant)',
                'Annual Function Grant': 'F.01.29 (Annual Function)', 'PTM Grant': 'F.01.30 (PTM Grant)'
            }
            if selected_text in mapping_dict: self.g_pfms_code.text = mapping_dict[selected_text]
        self.g_tx_type.bind(text=auto_sync_pfms_code)
        
        scroll = ScrollView(do_scroll_x=True, do_scroll_y=True, size_hint=(1, 1))
        grid_table = GridLayout(cols=12, spacing=(1, 1), size_hint_x=None, size_hint_y=None, padding=(5, 5, 5, 6))
        grid_table.bind(minimum_height=grid_table.setter('height'))
        
        col_w_grt = [dp(150), dp(85), dp(95), dp(90), dp(90), dp(90), dp(90), dp(130), dp(105), dp(105), dp(95), dp(60)] if is_mob else [135, 76, 86, 80, 80, 80, 80, 115, 95, 95, 83, 50]
        grid_table.width = sum(col_w_grt)
        grid_table.cols_minimum = {i: col_w_grt[i] for i in range(12)}

        with grid_table.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            self.grt_bg = Rectangle(size=grid_table.size, pos=grid_table.pos)
        grid_table.bind(size=lambda ins, val: setattr(self.grt_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.grt_bg, 'pos', ins.pos))
        
        def make_grant_cell_lbl(txt, bg_col, col_idx, is_bold=False, txt_col=(0,0,0,1)):
            lbl = Label(text=txt, color=txt_col, bold=is_bold, font_size=sp(11.5) if is_mob else 10.5, size_hint_x=None, width=col_w_grt[col_idx], size_hint_y=None, height=dp(40) if is_mob else 36, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(*bg_col)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl

        headers_grant = ['GRANT HEAD', 'PFMS CODE', 'REC DATE', 'OPENING', 'RECEIVED', 'TOTAL BAL', 'EXPENSE', 'VENDOR / FIRM', 'PAY MODE', 'VOUCHER / PFMS', 'FINAL BAL', 'ACTION']
        for i, h in enumerate(headers_grant):
            grid_table.add_widget(make_grant_cell_lbl(h, (0.05, 0.25, 0.45, 1), i, is_bold=True, txt_col=(1,1,1,1)))
            
        if os.path.exists(GRANT_FILE):
            try:
                df_ledger = pd.read_excel(GRANT_FILE, dtype=str)
                for idx, row in df_ledger.iterrows():
                    c_bg = (0.98, 0.97, 0.94, 1) if idx % 2 == 0 else (0.94, 0.95, 0.92, 1)
                    grid_table.add_widget(make_grant_cell_lbl(str(row.get('Grant Head','')), c_bg, 0))
                    grid_table.add_widget(make_grant_cell_lbl(str(row.get('PFMS Code','F.01.18')), c_bg, 1, is_bold=True, txt_col=(0.4, 0.2, 0, 1)))
                    grid_table.add_widget(make_grant_cell_lbl(str(row.get('Received Date','')), c_bg, 2))
                    grid_table.add_widget(make_grant_cell_lbl(f"{float(row.get('Opening Balance',0) or 0):.2f}", c_bg, 3))
                    grid_table.add_widget(make_grant_cell_lbl(f"+{float(row.get('Amount Received',0) or 0):.2f}", c_bg, 4, is_bold=True, txt_col=(0, 0.5, 0, 1)))
                    grid_table.add_widget(make_grant_cell_lbl(f"{float(row.get('Total Balance',0) or 0):.2f}", c_bg, 5))
                    grid_table.add_widget(make_grant_cell_lbl(f"-{float(row.get('Expenditure Amount',0) or 0):.2f}", c_bg, 6, is_bold=True, txt_col=(0.75, 0, 0, 1)))
                    grid_table.add_widget(make_grant_cell_lbl(str(row.get('Vendor Name','---')), c_bg, 7))
                    grid_table.add_widget(make_grant_cell_lbl(str(row.get('Payment Mode','PFMS')), c_bg, 8))
                    grid_table.add_widget(make_grant_cell_lbl(str(row.get('Voucher No','')), c_bg, 9))
                    grid_table.add_widget(make_grant_cell_lbl(f"{float(row.get('Final Balance',0) or 0):.2f}", c_bg, 10, is_bold=True, txt_col=(0, 0.35, 0.7, 1)))
                    
                    btn_cell = BoxLayout(size_hint_x=None, width=col_w_grt[11], size_hint_y=None, height=dp(40) if is_mob else 36, padding=3)
                    with btn_cell.canvas.before: 
                        Color(*c_bg)
                        btn_cell.rect = Rectangle(size=btn_cell.size, pos=btn_cell.pos)
                    btn_cell.bind(size=lambda ins, val: setattr(btn_cell.rect, 'size', ins.size), pos=lambda ins, val: setattr(btn_cell.rect, 'pos', ins.pos))
                    
                    btn_del = Button(text='DEL', size_hint=(1, 1), background_normal='', background_color=(0.75, 0.1, 0.1, 1), bold=True, font_size=10)
                    btn_del.bind(on_press=lambda x, row_idx=idx: self.delete_grant_ledger_row(row_idx))
                    btn_cell.add_widget(btn_del)
                    grid_table.add_widget(btn_cell)
            except Exception as grt_err:
                print("Grant List Load Error:", str(grt_err))
                
        scroll.add_widget(grid_table)
        self.content_area.add_widget(scroll)
        auto_sync_pfms_code(self.g_tx_type, self.g_tx_type.text)
        
        self.grant_seq = grant_master_tabs_list
        self.grant_popup_focus_index = 0
        
        def update_grant_local_widget_colors():
            for w in self.grant_seq:
                w_type = str(type(w))
                if ('CustomText' in w_type or 'TextInput' in w_type) and hasattr(w, 'background_color'):
                    w.background_color = (1, 1, 1, 1)
                if hasattr(w, 'set_visual_focus'):
                    w.set_visual_focus(False)
                elif hasattr(w, 'state'):
                    w.state = 'normal'
                if ('Spinner' in str(type(w)) or 'CustomSpinner' in str(type(w))) and hasattr(w, 'dismiss'):
                    w.dismiss()
                    w.is_open = False
                    
            if self.grant_popup_focus_index < len(self.grant_seq):
                target_w = self.grant_seq[self.grant_popup_focus_index]
                target_type = str(type(target_w))
                
                if hasattr(target_w, 'set_visual_focus'):
                    target_w.set_visual_focus(True)
                    
                if 'CustomText' in target_type or 'TextInput' in target_type:
                    target_w.background_color = (0.9, 1.0, 0.9, 1)
                    target_w.focus = True
                elif 'CustomSpinner' in target_type or 'Spinner' in target_type:
                    pass
                elif 'Button' in target_type:
                    target_w.state = 'down'

        def grant_local_keyboard_hook(window_instance, key, scancode, codepoint, modifiers):
            if self.current_view != 'grant_details': return False
            num_w = len(self.grant_seq)
            current_w = self.grant_seq[self.grant_popup_focus_index] if self.grant_popup_focus_index < num_w else None
            
            if key in (273, 274, 275, 276):
                if current_w and ('CustomSpinner' in str(type(current_w)) or 'Spinner' in str(type(current_w))):
                    vals = current_w.values
                    s_idx = vals.index(current_w.text) if current_w.text in vals else -1
                    shift_val = -1 if key in (273, 276) else 1
                    current_w.text = vals[(s_idx + shift_val) % len(vals)]
                    return True
                
                shift = -1 if key in (273, 276) else 1
                self.grant_popup_focus_index = (self.grant_popup_focus_index + shift) % num_w
                update_grant_local_widget_colors(); return True
                
            elif key in (9, 13, 271):
                if current_w and ('Button' in str(type(current_w))):
                    current_w.state = 'normal'
                    if key in (13, 271): current_w.trigger_action(); return True
                
                shift = -1 if 'shift' in modifiers else 1
                self.grant_popup_focus_index = (self.grant_popup_focus_index + shift) % num_w
                update_grant_local_widget_colors(); return True
            return False

        from kivy.core.window import Window
        Window.bind(on_key_down=grant_local_keyboard_hook)
        from kivy.clock import Clock
        Clock.schedule_once(lambda dt: update_grant_local_widget_colors(), 0.05)

    def refresh_grant_head_opening_balance(self, selected_head):
        GRANT_FILE = 'School_Grant_Database.xlsx'
        head_balance = 0.00
        if os.path.exists(GRANT_FILE):
            try:
                df_b = pd.read_excel(GRANT_FILE, dtype=str)
                for _, r_b in df_b.iterrows():
                    if str(r_b.get('Grant Head', '')).strip().lower() == selected_head.strip().lower():
                        val_fb = str(r_b.get('Final Balance', '')).strip()
                        if val_fb and val_fb.lower() != 'nan':
                            head_balance = float(val_fb)
            except Exception: pass
        try: self.g_open_bal.text = f"{head_balance:.2f}"
        except Exception: pass

    def action_process_and_save_grant_details(self, instance):
        import os
        GRANT_FILE = 'School_Grant_Database.xlsx'
        try:
            tx_type = self.g_tx_type.text.strip()
            p_code = self.g_pfms_code.text.split(' ')[0].strip()
            r_date = self.g_rec_date.text.strip()
            o_bal = self.g_open_bal.text.strip()
            r_amt = self.g_rec_amt.text.strip()
            e_amt = self.g_exp_amt.text.strip()
            v_name = self.g_vendor.text.strip() if self.g_vendor.text.strip() else "---"
            p_mode = self.g_pay_mode.text.strip()
            v_no = self.g_voucher.text.strip() if self.g_voucher.text.strip() else "---"
            
            opening_bal = round(float(o_bal) if o_bal else 0.00, 2)
            received_amt = round(float(r_amt) if r_amt else 0.00, 2)
            expenditure_amt = round(float(e_amt) if e_amt else 0.00, 2)
            
            total_balance = round(opening_bal + received_amt, 2)
            final_balance = round(total_balance - expenditure_amt, 2)
            
            new_row = {
                'Grant Head': str(tx_type), 'PFMS Code': str(p_code), 'Received Date': str(r_date), 
                'Opening Balance': opening_bal, 'Amount Received': received_amt, 'Total Balance': total_balance, 
                'Expenditure Amount': expenditure_amt, 'Vendor Name': str(v_name), 'Payment Mode': str(p_mode), 
                'Voucher No': str(v_no), 'Final Balance': final_balance
            }
            new_df = pd.DataFrame([new_row])
            if not os.path.exists(GRANT_FILE): new_df.to_excel(GRANT_FILE, index=False)
            else:
                old_df = pd.read_excel(GRANT_FILE); pd.concat([old_df, new_df], ignore_index=True).to_excel(GRANT_FILE, index=False)
                
            self.popup('Success', f'Grant transaction locked successfully under PFMS Code {p_code}!')
            self.load_grant_details_view()
        except Exception as e: self.popup('System Block Error', f"File writing error: {str(e)}")

    def delete_grant_ledger_row(self, row_index):
        GRANT_FILE = 'School_Grant_Database.xlsx'
        try:
            if os.path.exists(GRANT_FILE):
                df = pd.read_excel(GRANT_FILE); df = df.drop(df.index[row_index]); df.to_excel(GRANT_FILE, index=False); self.load_grant_details_view()
        except Exception: pass

    def generate_grant_report_pdf(self, is_annual=False):
        import os
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors
        from datetime import datetime
        current_dt = datetime.now()
        
        try:
            scr_date_parts = self.g_rec_date.text.strip().split('-')
            target_m_code = str(scr_date_parts[1]).strip()
            target_y_code = str(scr_date_parts[2]).strip()
        except Exception:
            target_m_code = current_dt.strftime('%m')
            target_y_code = current_dt.strftime('%Y')
            
        GRANT_FILE = 'School_Grant_Database.xlsx'
        if not os.path.exists(GRANT_FILE):
            self.popup('Alert', 'Grant Details Database is completely empty!'); return
            
        try:
            df_l = pd.read_excel(GRANT_FILE, dtype=str)
            rev_months_map = {'01':'JANUARY', '02':'FEBRUARY', '03':'MARCH', '04':'APRIL', '05':'MAY', '06':'JUNE', '07':'JULY', '08':'AUGUST', '09':'SEPTEMBER', '10':'OCTOBER', '11':'NOVEMBER', '12':'DECEMBER'}
            display_month_heading = rev_months_map.get(target_m_code, current_dt.strftime('%B').upper())
            
            valid_rows = []
            if is_annual:
                for _, r_item in df_l.iterrows():
                    if str(target_y_code) in str(r_item.get('Received Date', '')):
                        valid_rows.append(dict(r_item))
                heading_title_text = f"ANNUAL SCHOOL GRANT DETAILS PASSBOOK LEDGER (PFMS LOCK) • YEAR: {target_y_code}"
                out_pdf_name = f"School_Annual_Grant_Ledger_{target_y_code}.pdf"
            else:
                for _, r_item in df_l.iterrows():
                    raw_date_str = str(r_item.get('Received Date', '')).strip()
                    if '-' in raw_date_str:
                        date_parts = raw_date_str.split('-')
                        if len(date_parts) == 3:
                            if str(date_parts[1]).strip() == target_m_code and str(date_parts[2]).strip() == target_y_code:
                                valid_rows.append(dict(r_item))
                heading_title_text = f"MONTHLY SCHOOL GRANT DETAILS PASSBOOK LEDGER (PFMS LOCK) • PERIOD: {display_month_heading} {target_y_code}"
                out_pdf_name = f"School_Monthly_Grant_Ledger_{display_month_heading}_{target_y_code}.pdf"
            filtered_df = pd.DataFrame(valid_rows) if valid_rows else pd.DataFrame()
                
            if filtered_df.empty:
                self.popup('No Transactions', f'No registered grant records found for the selected period.'); return
                
            heads_to_track = ['Composite School Grant', 'Library Grant', 'Sports & Physical Education', 'Self Defense Training', 'Balika Manch', 'SMC Training', 'Eco Club', 'TLM Grant', 'OoSC Grant', 'UDISE Grant', 'Annual Function Grant', 'PTM Grant']
            summary_received_dict = {h: 0.00 for h in heads_to_track}
            summary_used_dict = {h: 0.00 for h in heads_to_track}
            summary_final_dict = {h: 0.00 for h in heads_to_track}
            
            for _, r_row in filtered_df.iterrows():
                t_type = str(r_row.get('Grant Head', '')).strip()
                if t_type in heads_to_track:
                    summary_received_dict[t_type] += float(r_row.get('Amount Received', 0.00))
                    summary_used_dict[t_type] += abs(float(r_row.get('Expenditure Amount', 0.00)))
                    summary_final_dict[t_type] = float(r_row.get('Final Balance', 0.00))
                    
            doc_pdf = SimpleDocTemplate(out_pdf_name, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=15)
            pdf_story = []
            
            NAVY_THEME = colors.HexColor("#0A3663"); LIGHT_BLUE = colors.HexColor("#EBF3FA")
            h_main = ParagraphStyle('H_M_G', fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=NAVY_THEME, alignment=1)
            h_sub = ParagraphStyle('H_S_G', fontName='Helvetica-Bold', fontSize=10.5, leading=14, textColor=colors.black, alignment=1)
            
            # ✨ [सुधार]: मुख्य तालिका के हेडर और डेटा फ़ॉन्ट्स को बढ़ाकर बड़ा (fontSize=9) किया गया ताकि साफ़ दिखे
            th_style = ParagraphStyle('T_H_G', fontName='Helvetica-Bold', fontSize=8.5, leading=11, textColor=colors.white, alignment=1)
            td_bold = ParagraphStyle('T_D_B_G', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=colors.black, alignment=1)
            td_norm = ParagraphStyle('T_D_N_G', fontName='Helvetica', fontSize=9, leading=12, textColor=colors.black, alignment=1)
            
            smry_title = ParagraphStyle('S_T_G', fontName='Helvetica-Bold', fontSize=6, leading=8, textColor=NAVY_THEME, alignment=1)
            smry_val_rcvd = ParagraphStyle('S_V_R', fontName='Helvetica', fontSize=7, leading=9, textColor=colors.HexColor("#1B5E20"), alignment=1)
            smry_val_used = ParagraphStyle('S_V_U', fontName='Helvetica', fontSize=7, leading=9, textColor=colors.HexColor("#B71C1C"), alignment=1)
            smry_val_bal = ParagraphStyle('S_V_B', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.HexColor("#0D47A1"), alignment=1)
            
            pdf_story.append(Spacer(1, 15))
            pdf_story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_main))
            pdf_story.append(Paragraph(f"<b>{heading_title_text}</b>", h_sub))
            pdf_story.append(Spacer(1, 12))
            
            row_headers = [Paragraph(f"<b>{h.replace(' School', '').replace(' Education', '')}</b>", smry_title) for h in heads_to_track]
            row_rcvd = [Paragraph(f"Rcvd: {summary_received_dict[h]:.0f}", smry_val_rcvd) for h in heads_to_track]
            row_used = [Paragraph(f"Used: {summary_used_dict[h]:.0f}", smry_val_used) for h in heads_to_track]
            row_bal = [Paragraph(f"<b>Bal: {summary_final_dict[h]:.0f}</b>", smry_val_bal) for h in heads_to_track]
            
            summary_matrix = [row_headers, row_rcvd, row_used, row_bal]
            w_box_unit = 812.0 / 12.0
            t_summary = Table(summary_matrix, colWidths=[w_box_unit]*12)
            
            t_summary.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 1.2, NAVY_THEME), ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#F0F5FA")), 
                ('BACKGROUND', (0,1), (-1,1), colors.HexColor("#E8F5E9")), ('BACKGROUND', (0,2), (-1,2), colors.HexColor("#FFEBEE")), ('BACKGROUND', (0,3), (-1,3), colors.HexColor("#E3F2FD")), 
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('TOPPADDING', (0,0), (-1,-1), 4), ('BOTTOMPADDING', (0,0), (-1,-1), 4)
            ]))
            pdf_story.append(t_summary); pdf_story.append(Spacer(1, 15))
            
            reg_headers = [Paragraph("<b>GRANT HEAD</b>", th_style), Paragraph("<b>PFMS CODE</b>", th_style), Paragraph("<b>REC DATE</b>", th_style), Paragraph("<b>OPENING BAL</b>", th_style), Paragraph("<b>BUDGET RCVD</b>", th_style), Paragraph("<b>TOTAL BAL</b>", th_style), Paragraph("<b>EXPENDITURE</b>", th_style), Paragraph("<b>VENDOR / FIRM NAME</b>", th_style), Paragraph("<b>PAY MODE</b>", th_style), Paragraph("<b>VOUCHER / PFMS NO</b>", th_style), Paragraph("<b>FINAL BALANCE</b>", th_style)]
            reg_table_rows = [reg_headers]
            
            for idx, r in filtered_df.iterrows():
                reg_table_rows.append([
                    Paragraph(str(r.get('Grant Head','')), td_norm), Paragraph(str(r.get('PFMS Code','F.01.18')), td_bold), Paragraph(str(r.get('Received Date','')), td_norm),
                    Paragraph(f"{float(r.get('Opening Balance',0)):.2f}", td_norm), Paragraph(f"+{float(r.get('Amount Received',0)):.2f}", td_bold),
                    Paragraph(f"{float(r.get('Total Balance',0)):.2f}", td_norm), Paragraph(f"-{float(r.get('Expenditure Amount',0)):.2f}", td_bold),
                    Paragraph(str(r.get('Vendor Name','---')), td_norm), Paragraph(str(r.get('Payment Mode','PFMS')), td_norm),
                    Paragraph(str(r.get('Voucher No','')), td_norm), Paragraph(f"<b>{float(r.get('Final Balance',0)):.2f}</b>", td_bold)
                ])
                
            w_tx, w_pf, w_dt, w_box, w_vn = 110, 52, 60, 72, 86
            t_register = Table(reg_table_rows, colWidths=[w_tx, w_pf, w_dt, w_box, w_box, w_box, w_box, w_vn, w_box, w_box, w_box], repeatRows=1)
            t_style_rules = [('GRID', (0,0), (-1,-1), 0.8, colors.HexColor("#595959")), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('BACKGROUND', (0,0), (-1,0), NAVY_THEME), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('TOPPADDING', (0,0), (-1,-1), 6), ('BOTTOMPADDING', (0,0), (-1,-1), 6)]
            for i in range(1, len(reg_table_rows)):
                if i % 2 == 0: t_style_rules.append(('BACKGROUND', (0, i), (-1, i), LIGHT_BLUE))
            t_register.setStyle(TableStyle(t_style_rules))
            pdf_story.append(t_register); pdf_story.append(Spacer(1, 45))
            
            w_sig_panel = 390
            t_sig = Table([[Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)], [Paragraph("SMC CHAIRMAN SIGNATURE", td_bold), Paragraph("HEADMASTER SEAL & SIGNATURE", td_bold)]], colWidths=[w_sig_panel, w_sig_panel])
            t_sig.setStyle(TableStyle([('GRID', (0,0), (-1,-1), 0, colors.white), ('VALIGN', (0,0), (-1,-1), 'BOTTOM'), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('TOPPADDING', (0,0), (-1,-1), 10)]))
            pdf_story.append(t_sig)
            
            def draw_ledger_decorations(canvas, document):
                canvas.saveState()
                if os.path.exists(get_exe_safe_path("basic.png")):
                    canvas.drawImage(get_exe_safe_path("basic.png"), 25, 520, width=52, height=52, mask='auto')
                logo_p = get_exe_safe_path('logo.png')
                if os.path.exists(logo_p):
                    canvas.drawImage(logo_p, 765, 520, width=52, height=52, mask='auto')
                    canvas.saveState()
                    canvas.setFillAlpha(0.06)
                    canvas.drawImage(logo_p, 296, 145, width=250, height=250, mask='auto')
                    canvas.restoreState()
                canvas.restoreState()
                
            doc_pdf.build(pdf_story, onFirstPage=draw_ledger_decorations)
            self.popup('Report Hub', f"Grant Progress Report Compiled Successfully!\nSaved: {out_pdf_name}")
            open_file_cross_platform(out_pdf_name)
        except Exception as ex:
            self.popup('Print Error', f"Grant PDF Compilation Failed: {str(ex)}")

        # =========================================================================
    # 🏛️ MASTER MODULE: SMC COMMITTEE (11 ELECTED + 4 EX-OFFICIO) - PART 1
    # =========================================================================
    def load_smc_details_view(self):
        self.content_area.clear_widgets()
        self.current_view = 'smc_details'
        is_mob = (kivy_platform != 'win')
        from kivy.uix.widget import Widget

        ctrl_bar = GridLayout(cols=2, size_hint_y=None, height=dp(48) if is_mob else 50, spacing=dp(8) if is_mob else 12, padding=5)
        ctrl_bar.add_widget(Label(text='SMC Session:', color=(0, 0, 0, 1), bold=True, font_size=sp(13.5) if is_mob else 13.5))

        session_values = [f"{year}-{year+2}" for year in range(2026, 2051, 2)]
        self.smc_session_spinner = CustomSpinner(text='2026-2028', values=tuple(session_values), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.smc_session_spinner.bind(text=lambda sp, tx: self.refresh_smc_members_grid())
        ctrl_bar.add_widget(self.smc_session_spinner)
        self.content_area.add_widget(ctrl_bar)
        self.content_area.add_widget(Widget(size_hint_y=None, height=dp(6) if is_mob else 10))

        main_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.smc_main_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(12) if is_mob else 15, padding=5)
        self.smc_main_layout.bind(minimum_height=self.smc_main_layout.setter('height'))

        main_scroll.add_widget(self.smc_main_layout)
        self.content_area.add_widget(main_scroll)

        self.refresh_smc_members_grid()

    def refresh_smc_members_grid(self):
        self.smc_main_layout.clear_widgets()
        SMC_FILE = 'SMC_Members_Database.xlsx'
        is_mob = (kivy_platform != 'win')
        import os
        from kivy.graphics import Color, Rectangle
        from kivy.uix.widget import Widget
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.label import Label
        from kivy.uix.button import Button
        from kivy.uix.image import Image

        current_session = self.smc_session_spinner.text.strip()

        existing_records = []
        used_snos = set()
        # 2026-2028 चुनने पर पुराने 2026-2027 के रिकॉर्ड्स भी साथ दिखेंगे
        valid_sessions = {current_session}
        if current_session in ['2026-2027', '2026-2028']:
            valid_sessions.update(['2026-2027', '2026-2028', '2026-27', '2026-28', ''])

        if os.path.exists(SMC_FILE):
            try:
                df_db = pd.read_excel(SMC_FILE, dtype=str)
                for _, r_s in df_db.iterrows():
                    raw_sess = str(r_s.get('Session', '')).strip()
                    if raw_sess.lower() in ['nan', 'none']:
                        raw_sess = ''
                    if raw_sess in valid_sessions:
                        rec_d = {k: ('' if str(v).strip().lower() in ['nan', 'none'] else str(v).strip()) for k, v in dict(r_s).items()}
                        if rec_d.get('Member Name'):
                            existing_records.append(rec_d)
                            try:
                                used_snos.add(int(float(rec_d.get('S.No.', 0))))
                            except Exception:
                                pass
            except Exception as smc_err:
                print("SMC Read Log:", str(smc_err))

        def _get_next_auto_sno(is_ex_officio=False):
            rng = range(12, 16) if is_ex_officio else range(1, 12)
            for n in rng:
                if n not in used_snos:
                    return str(n)
            return "12" if is_ex_officio else "1"

        master_form_box = BoxLayout(
            orientation='vertical' if is_mob else 'horizontal',
            size_hint_y=None,
            height=dp(725) if is_mob else 410,
            spacing=dp(12) if is_mob else 15,
            padding=5
        )

        left_form = GridLayout(
            cols=2,
            spacing=(dp(8), dp(8)) if is_mob else (12, 8),
            size_hint=(1, None) if is_mob else (0.62, 1),
            height=dp(555) if is_mob else 400,
            padding=5
        )
        smc_master_tabs_list = [self.smc_session_spinner]
        self.smc_fields = {}

        ex_officio_roles = ('Secretary (H.M.)', 'A.N.M.', 'Lekhpal', 'Ward Member')
        all_designations = ('Chairman', 'Vice-Chairman', 'Parent Member', 'Secretary (H.M.)', 'A.N.M.', 'Lekhpal', 'Ward Member')

        fields_config = [
            ('Sr. No. (Auto)', 'readonly', _get_next_auto_sno(False), None),
            ('Designation', 'spinner', all_designations, None),
            ('Member Name', 'text', 'Enter Member Name', None),
            ('Gender', 'spinner', ('Male', 'Female'), None),
            ("Father's / Husband's Name", 'text', "Father's or Husband's Name", None),
            ("Parent's Child Name", 'text', 'Child Studying in School', None),
            ("Parent's Child Class", 'spinner', ('Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5'), None),
            ('Aadhaar Number', 'text', '12 Digit Aadhaar', 12),
            ('Mobile Number', 'text', '10 Digit Mobile', 10)
        ]

        for label_text, f_type, placeholder, char_limit in fields_config:
            lbl_c = Label(text=label_text, color=(0, 0, 0, 1), bold=True, font_size=sp(12.5) if is_mob else 13, halign='left', valign='middle')
            lbl_c.bind(size=lbl_c.setter('text_size'))
            left_form.add_widget(lbl_c)

            if f_type == 'spinner':
                default_val = placeholder[0] if isinstance(placeholder, tuple) else str(placeholder)
                spin = CustomSpinner(text=default_val, values=placeholder, size_hint_y=None, height=dp(42) if is_mob else 36)
                left_form.add_widget(spin)
                smc_master_tabs_list.append(spin)
                self.smc_fields[label_text] = spin
            elif f_type == 'readonly':
                txt = CustomText(text=str(placeholder), readonly=True, halign='center', size_hint_y=None, height=dp(42) if is_mob else 36, background_color=(0.88, 0.94, 0.88, 1))
                left_form.add_widget(txt)
                self.smc_fields[label_text] = txt
            else:
                only_dig = (label_text in ['Aadhaar Number', 'Mobile Number'])
                txt = CustomText(max_chars=char_limit, only_digits=only_dig, multiline=False, hint_text=placeholder, halign='center', size_hint_y=None, height=dp(42) if is_mob else 36)
                left_form.add_widget(txt)
                smc_master_tabs_list.append(txt)
                self.smc_fields[label_text] = txt

        self.is_smc_update_mode = False
        self.target_smc_sno_key = ""

        def on_designation_change(spinner_ins, selected_role):
            is_exo = selected_role in ex_officio_roles
            child_name_w = self.smc_fields["Parent's Child Name"]
            child_cls_w = self.smc_fields["Parent's Child Class"]

            if not self.is_smc_update_mode:
                if selected_role == 'Secretary (H.M.)':
                    self.smc_fields['Sr. No. (Auto)'].text = '12'
                elif selected_role == 'A.N.M.':
                    self.smc_fields['Sr. No. (Auto)'].text = '13'
                elif selected_role == 'Lekhpal':
                    self.smc_fields['Sr. No. (Auto)'].text = '14'
                elif selected_role == 'Ward Member':
                    self.smc_fields['Sr. No. (Auto)'].text = '15'
                else:
                    self.smc_fields['Sr. No. (Auto)'].text = _get_next_auto_sno(False)

            if is_exo:
                child_name_w.text = 'N/A (Ex-Officio)'
                child_name_w.disabled = True
                child_name_w.background_color = (0.85, 0.85, 0.85, 1)
                child_cls_w.disabled = True
            else:
                if child_name_w.text == 'N/A (Ex-Officio)':
                    child_name_w.text = ''
                child_name_w.disabled = False
                child_name_w.background_color = (1, 1, 1, 1)
                child_cls_w.disabled = False

        self.smc_fields['Designation'].bind(text=on_designation_change)
        # 📸 [भाग 2]: फोटो पैनल और ऐक्शन बटन्स
        right_photo_panel = BoxLayout(
            orientation='horizontal' if is_mob else 'vertical',
            size_hint=(1, None) if is_mob else (0.38, 1),
            height=dp(145) if is_mob else 400,
            padding=dp(8) if is_mob else 10,
            spacing=dp(12) if is_mob else 10
        )
        with right_photo_panel.canvas.before:
            Color(0.95, 0.96, 0.98, 1)
            right_photo_panel.rect = Rectangle(size=right_photo_panel.size, pos=right_photo_panel.pos)
        right_photo_panel.bind(size=lambda ins, val: setattr(right_photo_panel.rect, 'size', ins.size), pos=lambda ins, val: setattr(right_photo_panel.rect, 'pos', ins.pos))

        if not is_mob:
            right_photo_panel.add_widget(Label(text='📸 SMC MEMBER PHOTO', font_size=13, bold=True, color=(0.05, 0.25, 0.45, 1), size_hint_y=None, height=25))

        self.smc_photo_widget = Image(source='', size_hint=(None, None), size=(dp(110), dp(132)) if is_mob else (130, 145), allow_stretch=True, keep_ratio=False, pos_hint={'center_x': 0.5, 'center_y': 0.5})
        right_photo_panel.add_widget(self.smc_photo_widget)
        self.smc_photo_path_str = ""

        def _get_smc_photo_path():
            os.makedirs('SMC_Photos', exist_ok=True)
            s_no_v = self.smc_fields['Sr. No. (Auto)'].text.strip() or '1'
            m_nm = self.smc_fields['Member Name'].text.strip().replace(' ', '_')
            clean_nm = ''.join(c for c in m_nm if c.isalnum() or c == '_') or 'Member'
            return os.path.abspath(os.path.join('SMC_Photos', f"SMC_{current_session.replace('-','_')}_No{s_no_v}_{clean_nm}.jpg"))

        btn_capture_smc = Button(text="CAMERA" if is_mob else "📸 LIVE Snap Camera", font_size=sp(12) if is_mob else 11, bold=True, size_hint=(None, None) if is_mob else (1, None), width=dp(105), height=dp(38) if is_mob else 36, background_color=(0.1, 0.45, 0.65, 1))
        def smc_snap_action(instance):
            dest_path = _get_smc_photo_path()
            if kivy_platform == 'win':
                try:
                    import cv2
                    cam = cv2.VideoCapture(0)
                    if not cam.isOpened():
                        raise Exception("Camera missing")
                    self.popup('Camera Guide', "LIVE WEBCAM ACTIVE!\n\n1. Look at camera\n2. Press 'SPACEBAR' to capture\n3. Press 'ESC' to exit")
                    captured_raw = ""
                    while True:
                        ret, frame = cam.read()
                        if not ret: break
                        cv2.imshow("SMC MEMBER PHOTO CAPTURE", frame)
                        k = cv2.waitKey(1)
                        if k % 256 == 27: break
                        elif k % 256 == 32:
                            captured_raw = dest_path + ".win_raw.jpg"
                            cv2.imwrite(captured_raw, frame)
                            break
                    cam.release(); cv2.destroyAllWindows()
                    if captured_raw and os.path.exists(captured_raw):
                        def _after_smc_crop(comp_p):
                            if os.path.exists(captured_raw):
                                try:
                                    os.remove(captured_raw)
                                except Exception:
                                    pass
                            self.smc_photo_path_str = comp_p
                            self.smc_photo_widget.source = comp_p
                            self.smc_photo_widget.reload()
                            btn_capture_smc.text = "CAPTURED"
                            btn_capture_smc.background_color = (0.02, 0.45, 0.2, 1)
                        open_passport_crop_popup(captured_raw, dest_path, _after_smc_crop)
                except Exception:
                    self.popup('Camera Error', 'Could not open live webcam feed!')
            else:
                def on_smc_cam_ok(fp):
                    self.smc_photo_path_str = fp
                    self.smc_photo_widget.source = fp
                    self.smc_photo_widget.reload()
                    btn_capture_smc.text = "CAPTURED"
                    btn_capture_smc.background_color = (0.02, 0.45, 0.2, 1)
                capture_mobile_camera_safe(dest_path, on_smc_cam_ok, self.popup)
        btn_capture_smc.bind(on_press=smc_snap_action)

        btn_browse_smc = Button(text="GALLERY" if is_mob else "🖼️ BROWSE FROM GALLERY", font_size=sp(12) if is_mob else 11, bold=True, size_hint=(None, None) if is_mob else (1, None), width=dp(105), height=dp(38) if is_mob else 36, background_color=(0.2, 0.2, 0.2, 1))
        def smc_browse_action(instance):
            def on_smc_picked(p_path):
                if p_path and os.path.exists(p_path):
                    try:
                        dest_path = _get_smc_photo_path()
                        comp_p = compress_image_under_30kb(p_path, dest_path, max_kb=28)
                        self.smc_photo_path_str = comp_p
                        self.smc_photo_widget.source = comp_p
                        self.smc_photo_widget.reload()
                        btn_browse_smc.text = "ATTACHED"
                        btn_browse_smc.background_color = (0.02, 0.45, 0.2, 1)
                    except Exception:
                        pass
            select_file_cross_platform("Select SMC Member Photo", [("Image Files", "*.png *.jpg *.jpeg *.bmp")], on_smc_picked)
        btn_browse_smc.bind(on_press=smc_browse_action)

        if is_mob:
            cam_btns_col = BoxLayout(orientation='vertical', spacing=dp(10), padding=(0, dp(12)))
            cam_btns_col.add_widget(btn_capture_smc)
            cam_btns_col.add_widget(btn_browse_smc)
            cam_btns_col.add_widget(BoxLayout())
            right_photo_panel.add_widget(cam_btns_col)
            master_form_box.add_widget(right_photo_panel)
            master_form_box.add_widget(left_form)
        else:
            right_photo_panel.add_widget(btn_capture_smc)
            right_photo_panel.add_widget(btn_browse_smc)
            right_photo_panel.add_widget(BoxLayout())
            master_form_box.add_widget(left_form)
            master_form_box.add_widget(right_photo_panel)

        self.smc_main_layout.add_widget(master_form_box)

        action_bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 45, spacing=dp(10) if is_mob else 15, padding=(dp(4), 0) if is_mob else (30, 0, 30, 0))
        if is_mob:
            action_bar.size_hint_x = None
            action_bar.bind(minimum_width=action_bar.setter('width'))

        btn_save = Button(text='💾 SAVE SMC MEMBER' if is_mob else '💾 SAVE & ADD SMC MEMBER', background_color=(0.02, 0.45, 0.2, 1), bold=True, font_size=sp(12.5) if is_mob else 12.5, size_hint_x=None if is_mob else 1, width=dp(175))
        btn_clear = Button(text='🧹 CLEAR FORM' if is_mob else '🧹 CLEAR FORM FIELDS', background_color=(0.6, 0.1, 0.1, 1), bold=True, font_size=sp(12.5) if is_mob else 12.5, size_hint_x=None if is_mob else 1, width=dp(135))
        btn_print = Button(text='🖨️ PRINT PDF REPORT' if is_mob else '🖨️ PRINT SMC REGISTER (15 MEMBERS PDF)', background_color=(0.85, 0.45, 0.0, 1), bold=True, font_size=sp(12.5) if is_mob else 12.5, size_hint_x=None if is_mob else 1, width=dp(175))
        btn_id_smc = Button(text='🪪 ID CARDS', background_color=(0.08, 0.42, 0.78, 1), bold=True, font_size=sp(12.5) if is_mob else 12.5, size_hint_x=None if is_mob else 1, width=dp(135))
        
        def clear_smc_form_fields(instance=None):
            self.is_smc_update_mode = False
            self.target_smc_sno_key = ""
            self.smc_fields['Designation'].text = 'Chairman'
            self.smc_fields['Sr. No. (Auto)'].text = _get_next_auto_sno(False)
            for k_f, field_w in self.smc_fields.items():
                if k_f not in ['Sr. No. (Auto)', 'Designation', 'Gender', "Parent's Child Class"]:
                    field_w.text = ""
                    field_w.disabled = False
                    field_w.background_color = (1, 1, 1, 1)
            self.smc_fields["Parent's Child Class"].disabled = False
            self.smc_photo_path_str = ""
            self.smc_photo_widget.source = ""
            btn_save.text = '💾 SAVE SMC MEMBER' if is_mob else '💾 SAVE & ADD SMC MEMBER'
            btn_save.background_color = (0.02, 0.45, 0.2, 1)
            btn_capture_smc.text = "CAMERA" if is_mob else "📸 LIVE Snap Camera"
            btn_capture_smc.background_color = (0.1, 0.45, 0.65, 1)
            btn_browse_smc.text = "GALLERY" if is_mob else "🖼️ BROWSE FROM GALLERY"
            btn_browse_smc.background_color = (0.2, 0.2, 0.2, 1)

        def save_or_update_smc_member(instance):
            s_no_val = self.smc_fields['Sr. No. (Auto)'].text.strip()
            m_desig = self.smc_fields['Designation'].text.strip()
            m_name = self.smc_fields['Member Name'].text.strip()
            m_gender = self.smc_fields['Gender'].text.strip()
            m_father = self.smc_fields["Father's / Husband's Name"].text.strip()
            m_child = self.smc_fields["Parent's Child Name"].text.strip()
            m_c_cls = self.smc_fields["Parent's Child Class"].text.strip()
            m_aadhaar = self.smc_fields['Aadhaar Number'].text.strip()
            m_mob = self.smc_fields['Mobile Number'].text.strip()

            is_exo = m_desig in ex_officio_roles
            if not m_name:
                self.popup('Validation Error', 'Error: Member Name cannot be blank!'); return
            if not is_exo and not m_child:
                self.popup('Validation Error', "Error: Parent's Child Name is required for Elected Members!"); return
            if m_aadhaar and len(m_aadhaar) != 12:
                self.popup('Validation Error', 'Error: Aadhaar Number must be 12 digits!'); return
            if len(m_mob) != 10:
                self.popup('Validation Error', 'Error: Mobile Number must be 10 digits!'); return

            new_record = {
                'Session': current_session,
                'S.No.': s_no_val,
                'Member Type': 'Ex-Officio' if is_exo else 'Elected',
                'Designation': m_desig,
                'Member Name': m_name.upper(),
                'Gender': m_gender,
                "Father's / Husband's Name": m_father.upper(),
                "Parent's Child Name": '---' if is_exo else m_child.upper(),
                "Parent's Child Class": '---' if is_exo else m_c_cls,
                'Aadhaar No': m_aadhaar,
                'Mobile No': m_mob,
                'Photo Path': self.smc_photo_path_str
            }
            try:
                df_new = pd.DataFrame([new_record])
                if not os.path.exists(SMC_FILE):
                    df_new.to_excel(SMC_FILE, index=False)
                else:
                    df_old = pd.read_excel(SMC_FILE, dtype=str)
                    sno_to_drop = str(self.target_smc_sno_key if self.is_smc_update_mode else s_no_val).strip()
                    kept_rows = []
                    for _, r_old in df_old.iterrows():
                        r_sess = str(r_old.get('Session', '')).strip()
                        r_sno = str(r_old.get('S.No.', '')).strip().split('.')[0].strip()
                        if not (r_sess == current_session and r_sno == sno_to_drop):
                            kept_rows.append(dict(r_old))
                    cleaned_old = pd.DataFrame(kept_rows, columns=list(new_record.keys()))
                    pd.concat([cleaned_old, df_new], ignore_index=True).to_excel(SMC_FILE, index=False)

                if hasattr(self, '_excel_ram_cache'):
                    self._excel_ram_cache = {}

                msg = f"SMC Member '{m_name}' UPDATED!" if self.is_smc_update_mode else f"SMC Member '{m_name}' (Sr. {s_no_val}) SAVED!"
                self.popup('Success', msg)
                self.refresh_smc_members_grid()
            except Exception as e:
                self.popup('Failed', f"Storage Error: {str(e)}")

        btn_save.bind(on_press=save_or_update_smc_member)
        btn_clear.bind(on_press=clear_smc_form_fields)
        btn_print.bind(on_press=lambda x: self.generate_smc_report_pdf())
        btn_id_smc.bind(on_press=lambda x: self.generate_role_id_cards_pdf('smc'))

        action_bar.add_widget(btn_save); smc_master_tabs_list.append(btn_save)
        action_bar.add_widget(btn_clear); smc_master_tabs_list.append(btn_clear)
        action_bar.add_widget(btn_print); smc_master_tabs_list.append(btn_print)
        action_bar.add_widget(btn_id_smc); smc_master_tabs_list.append(btn_id_smc)
        if is_mob:
            act_s_scroll = ScrollView(size_hint=(1, None), height=dp(52), do_scroll_x=True, do_scroll_y=False)
            act_s_scroll.add_widget(action_bar)
            self.smc_main_layout.add_widget(act_s_scroll)
        else:
            self.smc_main_layout.add_widget(action_bar)
        self.smc_main_layout.add_widget(Widget(size_hint_y=None, height=dp(14) if is_mob else 12))
        lbl_list = Label(
            text='LIVE REGISTERED SMC MEMBERS LIST (Tap Row to Edit)',
            font_size=sp(13.5) if is_mob else 13.5,
            bold=True,
            color=(0.05, 0.25, 0.45, 1),
            size_hint_y=None,
            height=dp(30) if is_mob else 25,
            halign='left'
        )
        lbl_list.bind(size=lbl_list.setter('text_size'))
        self.smc_main_layout.add_widget(lbl_list)

        table_scroll = ScrollView(size_hint=(1, None), height=dp(280) if is_mob else 320, do_scroll_x=True, do_scroll_y=True)
        grid_table = GridLayout(cols=7, spacing=(1, 1), size_hint_x=None, size_hint_y=None, padding=2)
        grid_table.bind(minimum_height=grid_table.setter('height'))

        col_w = [dp(50), dp(155), dp(155), dp(135), dp(110), dp(72), dp(60)] if is_mob else [60, 235, 235, 195, 155, 100, 85]
        grid_table.width = sum(col_w)
        for i, w_slot in enumerate(col_w):
            grid_table.cols_minimum[i] = w_slot

        with grid_table.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            grid_table.rect = Rectangle(size=grid_table.size, pos=grid_table.pos)
        grid_table.bind(size=lambda ins, val: setattr(grid_table.rect, 'size', ins.size), pos=lambda ins, val: setattr(grid_table.rect, 'pos', ins.pos))

        def make_hdr_cell(txt, col_idx):
            lbl = Label(text=txt, color=(1, 1, 1, 1), bold=True, font_size=sp(11.5) if is_mob else 11, size_hint_x=None, width=col_w[col_idx], size_hint_y=None, height=dp(40) if is_mob else 34, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(0.05, 0.25, 0.45, 1)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl

        hdrs = ['Sr. No.', 'Name', "Father's/Husband's Name", 'Designation', 'Mobile No.', 'Photo', 'Action']
        for i, h in enumerate(hdrs):
            grid_table.add_widget(make_hdr_cell(h, i))

        def select_smc_row_for_edit(row_d):
            self.is_smc_update_mode = True
            s_no_v = str(row_d.get('S.No.', '1')).split('.')[0].strip()
            self.target_smc_sno_key = s_no_v
            self.smc_fields['Sr. No. (Auto)'].text = s_no_v

            desig_v = str(row_d.get('Designation', 'Parent Member')).strip()
            if desig_v in all_designations:
                self.smc_fields['Designation'].text = desig_v

            self.smc_fields['Member Name'].text = str(row_d.get('Member Name', '')).strip()
            g_v = str(row_d.get('Gender', 'Male')).strip()
            if g_v in ('Male', 'Female'):
                self.smc_fields['Gender'].text = g_v
            self.smc_fields["Father's / Husband's Name"].text = str(row_d.get("Father's / Husband's Name", '')).strip()

            if desig_v not in ex_officio_roles:
                c_nm = str(row_d.get("Parent's Child Name", '')).strip()
                self.smc_fields["Parent's Child Name"].text = '' if c_nm == '---' else c_nm
                c_cl = str(row_d.get("Parent's Child Class", 'Class 1')).strip()
                if c_cl in ('Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5'):
                    self.smc_fields["Parent's Child Class"].text = c_cl

            self.smc_fields['Aadhaar Number'].text = str(row_d.get('Aadhaar No', '')).split('.')[0].strip()
            self.smc_fields['Mobile Number'].text = str(row_d.get('Mobile No', '')).split('.')[0].strip()

            p_path = resolve_local_photo_path(row.get('Photo Path', ''), 'SMC_Photos')
            if p_path:
                im_thumb = Image(source=p_path, allow_stretch=True, keep_ratio=False)
                photo_cell.add_widget(im_thumb)
            else:
                photo_cell.add_widget(Label(text='No Pic', color=(0.4, 0.4, 0.4, 1), font_size=sp(10) if is_mob else 10))
            btn_save.text = '🆙 UPDATE SMC MEMBER' if is_mob else '🆙 UPDATE EXISTING SMC MEMBER'
            btn_save.background_color = (0.1, 0.35, 0.7, 1)
        def make_clickable_cell(txt, bg_c, col_idx, row_dict, is_bold=False):
            btn = Button(
                text=txt,
                color=(0, 0, 0, 1),
                bold=is_bold,
                font_size=sp(12) if is_mob else 11.5,
                size_hint_x=None,
                width=col_w[col_idx],
                size_hint_y=None,
                height=dp(84) if is_mob else 76,
                background_normal='',
                background_down=''
            )
            with btn.canvas.before:
                Color(*bg_c)
                btn.rect = Rectangle(size=btn.size, pos=btn.pos)
            btn.bind(size=lambda ins, val: setattr(btn.rect, 'size', ins.size), pos=lambda ins, val: setattr(btn.rect, 'pos', ins.pos))
            btn.bind(on_press=lambda x: select_smc_row_for_edit(row_dict))
            return btn

        def delete_smc_row(target_sno):
            try:
                df_old = pd.read_excel(SMC_FILE, dtype=str)
                kept_rows = []
                for _, r_o in df_old.iterrows():
                    r_sess = str(r_o.get('Session', '')).strip()
                    r_sno = str(r_o.get('S.No.', '')).strip().split('.')[0].strip()
                    if not (r_sess == current_session and r_sno == str(target_sno).strip()):
                        kept_rows.append(dict(r_o))
                pd.DataFrame(kept_rows, columns=df_old.columns).to_excel(SMC_FILE, index=False)
                if hasattr(self, '_excel_ram_cache'):
                    self._excel_ram_cache = {}
                self.popup('Deleted', f'SMC Member Sr. No. {target_sno} deleted!')
                self.refresh_smc_members_grid()
            except Exception as ex:
                self.popup('Error', f"Delete Failed: {str(ex)}")

        sorted_existing = sorted(existing_records, key=lambda x: int(float(x.get('S.No.', 99))) if str(x.get('S.No.', '')).replace('.', '', 1).isdigit() else 99)

        for r_idx, row in enumerate(sorted_existing):
            c_bg = (0.98, 0.98, 0.98, 1) if r_idx % 2 == 0 else (0.92, 0.94, 0.96, 1)
            sno_clean = str(row.get('S.No.', r_idx + 1)).split('.')[0].strip()
            mob_clean = str(row.get('Mobile No', '')).split('.')[0].strip()

            grid_table.add_widget(make_clickable_cell(sno_clean, c_bg, 0, row, is_bold=True))
            grid_table.add_widget(make_clickable_cell(row.get('Member Name', ''), c_bg, 1, row, is_bold=True))
            grid_table.add_widget(make_clickable_cell(row.get("Father's / Husband's Name", ''), c_bg, 2, row))
            grid_table.add_widget(make_clickable_cell(row.get('Designation', ''), c_bg, 3, row))
            grid_table.add_widget(make_clickable_cell(mob_clean, c_bg, 4, row))

            photo_cell = BoxLayout(size_hint_x=None, width=col_w[5], size_hint_y=None, height=dp(84) if is_mob else 76, padding=dp(3))
            with photo_cell.canvas.before:
                Color(*c_bg)
                photo_cell.rect = Rectangle(size=photo_cell.size, pos=photo_cell.pos)
            photo_cell.bind(size=lambda ins, val: setattr(photo_cell.rect, 'size', ins.size), pos=lambda ins, val: setattr(photo_cell.rect, 'pos', ins.pos))

            p_path = resolve_local_photo_path(row.get('Photo Path', ''), 'SMC_Photos')
            if p_path and os.path.exists(p_path):
                im_thumb = Image(source=p_path, allow_stretch=True, keep_ratio=False)
                photo_cell.add_widget(im_thumb)
            else:
                photo_cell.add_widget(Label(text='No Pic', color=(0.4, 0.4, 0.4, 1), font_size=sp(10) if is_mob else 10))
            grid_table.add_widget(photo_cell)

            btn_cell = BoxLayout(size_hint_x=None, width=col_w[6], size_hint_y=None, height=dp(84) if is_mob else 76, padding=dp(6))
            with btn_cell.canvas.before:
                Color(*c_bg)
                btn_cell.rect = Rectangle(size=btn_cell.size, pos=btn_cell.pos)
            btn_cell.bind(size=lambda ins, val: setattr(btn_cell.rect, 'size', ins.size), pos=lambda ins, val: setattr(btn_cell.rect, 'pos', ins.pos))

            btn_del = Button(text='🗑', background_color=(0.75, 0.1, 0.1, 1), font_size=sp(13) if is_mob else 11, bold=True)
            btn_del.bind(on_press=lambda instance, s_key=sno_clean: delete_smc_row(s_key))
            btn_cell.add_widget(btn_del)
            grid_table.add_widget(btn_cell)

        table_scroll.add_widget(grid_table)
        self.smc_main_layout.add_widget(table_scroll)

        self.smc_seq = smc_master_tabs_list
        self.smc_popup_focus_index = 0
    def action_save_smc_members_data(self, instance):
        pass

    # 🖨️ 🏛️ [मास्टर पीडीएफ प्रिंटर - 11 ELECTED + 4 EX-OFFICIO MEMBERS WITH PHOTO]
    def generate_smc_report_pdf(self):
        import os
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer, Image
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors

        current_session = self.smc_session_spinner.text.strip()
        SMC_FILE = 'SMC_Members_Database.xlsx'

        if not os.path.exists(SMC_FILE):
            self.popup('Alert', 'SMC Database is empty! Please save member details first.')
            return

        try:
            valid_sessions = {current_session}
            if current_session == '2026-2028':
                valid_sessions.add('2026-2027')

            df = pd.read_excel(SMC_FILE, dtype=str)
            records_by_sno = {}
            for _, r_smc in df.iterrows():
                if str(r_smc.get('Session', '')).strip() in valid_sessions:
                    try:
                        s_i = int(float(str(r_smc.get('S.No.', 0)).strip()))
                        records_by_sno[s_i] = {k: ('' if str(v).strip().lower() in ['nan', 'none'] else str(v).strip()) for k, v in dict(r_smc).items()}
                    except Exception:
                        pass

            if not records_by_sno:
                self.popup('No Data', f'No SMC records found for Session {current_session}.')
                return

            out_pdf_name = f"SMC_Committee_Register_{current_session.replace('-', '_')}.pdf"
            doc_pdf = SimpleDocTemplate(out_pdf_name, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=18)
            pdf_story = []

            NAVY_THEME = colors.HexColor("#0A3663")
            SUB_THEME = colors.HexColor("#1B4F72")
            LIGHT_BLUE = colors.HexColor("#F2F7FB")

            h_main = ParagraphStyle('H_M_S', fontName='Helvetica-Bold', fontSize=17, leading=21, textColor=NAVY_THEME, alignment=1)
            h_sub = ParagraphStyle('H_S_S', fontName='Helvetica-Bold', fontSize=10, leading=13, textColor=colors.black, alignment=1)
            sec_style = ParagraphStyle('SEC_S', fontName='Helvetica-Bold', fontSize=10.5, leading=13, textColor=colors.white, alignment=1)
            th_style = ParagraphStyle('T_H_S', fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=colors.white, alignment=1)
            td_bold = ParagraphStyle('T_D_B_S', fontName='Helvetica-Bold', fontSize=8, leading=10.5, textColor=colors.black, alignment=1)
            td_norm = ParagraphStyle('T_D_N_S', fontName='Helvetica', fontSize=8, leading=10.5, textColor=colors.black, alignment=1)

            pdf_story.append(Spacer(1, 8))
            pdf_story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_main))
            pdf_story.append(Paragraph(f"<b>SCHOOL MANAGEMENT COMMITTEE (SMC) CONSTITUTION REGISTER (SESSION: {current_session})</b>", h_sub))
            pdf_story.append(Spacer(1, 10))

            # --- PART A: 11 ELECTED MEMBERS ---
            sec1 = Table([[Paragraph("<b>PART - A : SMC ELECTED PARENT / GUARDIAN MEMBERS (11 MEMBERS)</b>", sec_style)]], colWidths=[812], rowHeights=[20])
            sec1.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), SUB_THEME), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
            pdf_story.append(sec1)

            elected_headers = [
                Paragraph("<b>Sr.</b>", th_style),
                Paragraph("<b>MEMBER NAME</b>", th_style),
                Paragraph("<b>FATHER / HUSBAND NAME</b>", th_style),
                Paragraph("<b>DESIGNATION</b>", th_style),
                Paragraph("<b>GENDER</b>", th_style),
                Paragraph("<b>CHILD NAME</b>", th_style),
                Paragraph("<b>CLASS</b>", th_style),
                Paragraph("<b>AADHAAR NO.</b>", th_style),
                Paragraph("<b>MOBILE NO.</b>", th_style),
                Paragraph("<b>PHOTO</b>", th_style)
            ]
            elected_rows = [elected_headers]

            for idx in range(1, 12):
                r = records_by_sno.get(idx, {})
                m_nm = r.get('Member Name', '').upper() or '--- (VACANT) ---'
                f_nm = r.get("Father's / Husband's Name", '').upper() or '---'
                desig = r.get('Designation', 'Chairman' if idx == 1 else ('Vice-Chairman' if idx == 2 else 'Parent Member'))
                gen = r.get('Gender', '---').upper() or '---'
                ch_nm = r.get("Parent's Child Name", '').upper() or '---'
                ch_cl = r.get("Parent's Child Class", '---') or '---'
                adh = str(r.get('Aadhaar No', '---')).split('.')[0].strip() or '---'
                mob = str(r.get('Mobile No', '---')).split('.')[0].strip() or '---'

                p_path = resolve_local_photo_path(r.get('Photo Path', ''), 'SMC_Photos')
                if p_path and os.path.exists(p_path):
                    try:
                        img_w = Image(p_path, width=15*mm, height=20*mm)
                    except Exception:
                        img_w = Paragraph("<i>No Pic</i>", td_norm)
                else:
                    img_w = Paragraph("<i>No Pic</i>", td_norm)
                elected_rows.append([
                    Paragraph(str(idx), td_bold),
                    Paragraph(m_nm, td_bold if idx in [1, 2] else td_norm),
                    Paragraph(f_nm, td_norm),
                    Paragraph(desig, td_bold if idx in [1, 2] else td_norm),
                    Paragraph(gen, td_norm),
                    Paragraph(ch_nm, td_norm),
                    Paragraph(ch_cl, td_norm),
                    Paragraph(adh, td_norm),
                    Paragraph(mob, td_norm),
                    img_w
                ])
            t_elected = Table(elected_rows, colWidths=[28, 120, 120, 95, 50, 105, 52, 92, 85, 65], repeatRows=1)
            st_elected = [
                ('GRID', (0, 0), (-1, -1), 0.8, colors.HexColor("#4A4A4A")),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BACKGROUND', (0, 0), (-1, 0), NAVY_THEME),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3)
            ]
            for i in range(1, len(elected_rows)):
                if i % 2 == 0:
                    st_elected.append(('BACKGROUND', (0, i), (-1, i), LIGHT_BLUE))
            t_elected.setStyle(TableStyle(st_elected))
            pdf_story.append(t_elected)
            pdf_story.append(Spacer(1, 10))

            # --- PART B: 4 EX-OFFICIO MEMBERS ---
            sec2 = Table([[Paragraph("<b>PART - B : SMC EX-OFFICIO GOVT. / LOCAL BODY MEMBERS (4 MEMBERS)</b>", sec_style)]], colWidths=[812], rowHeights=[20])
            sec2.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), SUB_THEME), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
            pdf_story.append(sec2)

            exo_headers = [
                Paragraph("<b>Sr.</b>", th_style),
                Paragraph("<b>OFFICER / MEMBER NAME</b>", th_style),
                Paragraph("<b>FATHER / HUSBAND NAME</b>", th_style),
                Paragraph("<b>EX-OFFICIO DESIGNATION</b>", th_style),
                Paragraph("<b>GENDER</b>", th_style),
                Paragraph("<b>AADHAAR NO.</b>", th_style),
                Paragraph("<b>MOBILE NO.</b>", th_style),
                Paragraph("<b>PHOTO</b>", th_style)
            ]
            exo_rows = [exo_headers]
            default_exo_titles = {12: 'Secretary (H.M.)', 13: 'A.N.M.', 14: 'Lekhpal', 15: 'Ward Member'}

            for e_idx, sno_k in enumerate(range(12, 16), start=1):
                r = records_by_sno.get(sno_k, {})
                m_nm = r.get('Member Name', '').upper() or '--- (VACANT) ---'
                f_nm = r.get("Father's / Husband's Name", '').upper() or '---'
                desig = r.get('Designation') or default_exo_titles[sno_k]
                gen = r.get('Gender', '---').upper() or '---'
                adh = str(r.get('Aadhaar No', '---')).split('.')[0].strip() or '---'
                mob = str(r.get('Mobile No', '---')).split('.')[0].strip() or '---'

                p_path = resolve_local_photo_path(r.get('Photo Path', ''), 'SMC_Photos')
                if p_path and os.path.exists(p_path):
                    try:
                        img_w = Image(p_path, width=15*mm, height=20*mm)
                    except Exception:
                        img_w = Paragraph("<i>No Pic</i>", td_norm)
                else:
                    img_w = Paragraph("<i>No Pic</i>", td_norm)

                exo_rows.append([
                    Paragraph(str(e_idx), td_bold),
                    Paragraph(m_nm, td_bold if sno_k == 12 else td_norm),
                    Paragraph(f_nm, td_norm),
                    Paragraph(desig, td_bold),
                    Paragraph(gen, td_norm),
                    Paragraph(adh, td_norm),
                    Paragraph(mob, td_norm),
                    img_w
                ])

            t_exo = Table(exo_rows, colWidths=[32, 160, 155, 135, 65, 105, 95, 65], repeatRows=1)
            st_exo = [
                ('GRID', (0, 0), (-1, -1), 0.8, colors.HexColor("#4A4A4A")),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BACKGROUND', (0, 0), (-1, 0), NAVY_THEME),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3)
            ]
            for i in range(1, len(exo_rows)):
                if i % 2 == 0:
                    st_exo.append(('BACKGROUND', (0, i), (-1, i), LIGHT_BLUE))
            t_exo.setStyle(TableStyle(st_exo))
            pdf_story.append(t_exo)
            pdf_story.append(Spacer(1, 22))

            t_sig = Table(
                [
                    [Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)],
                    [Paragraph("SMC SECRETARY (HEADMASTER)", td_bold), Paragraph("SMC CHAIRMAN SIGNATURE", td_bold)]
                ],
                colWidths=[406, 406]
            )
            t_sig.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'BOTTOM'), ('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
            pdf_story.append(t_sig)

            def draw_smc_decorations(canvas, document):
                canvas.saveState()
                if os.path.exists(get_exe_safe_path("basic.png")):
                    canvas.drawImage(get_exe_safe_path("basic.png"), 20, 535, width=48, height=46, mask='auto')
                logo_p = get_exe_safe_path("logo.png")
                if os.path.exists(logo_p):
                    canvas.drawImage(logo_p, 770, 535, width=48, height=46, mask='auto')
                    canvas.saveState()
                    canvas.setFillAlpha(0.04)
                    canvas.drawImage(logo_p, 296, 150, width=250, height=250, mask='auto')
                    canvas.restoreState()
                canvas.restoreState()

            doc_pdf.build(pdf_story, onFirstPage=draw_smc_decorations)
            self.popup('Report Hub', f"SMC Register (11 Elected + 4 Ex-Officio) PDF Compiled!\nSaved: {out_pdf_name}")
            open_file_cross_platform(out_pdf_name)
        except Exception as ex:
            self.popup('Print Error', f"PDF Compilation Failed: {str(ex)}")

     # =========================================================================
    # 🏛️ MASTER MODULE: COOK-CUM-HELPER DETAILS WITH LIVE WEBCAM & PURE WHITE UI
    # =========================================================================
    def load_cook_details_view(self):
        self.content_area.clear_widgets()
        self.current_view = 'cook_details'
        is_mob = (kivy_platform != 'win')
        from kivy.uix.widget import Widget
        
        ctrl_bar = GridLayout(cols=2, size_hint_y=None, height=dp(48) if is_mob else 50, spacing=dp(8) if is_mob else 12, padding=5)
        ctrl_bar.add_widget(Label(text='Cook Session:', color=(0,0,0,1), bold=True, font_size=sp(13.5) if is_mob else 13.5))
        
        session_values = [f"{year}-{year+1}" for year in range(2026, 2051)]
            
        self.cook_session_spinner = CustomSpinner(text='2026-2027', values=tuple(session_values), size_hint_y=None, height=dp(42) if is_mob else 36)
        self.cook_session_spinner.bind(text=lambda sp, tx: self.refresh_cook_members_grid())
        ctrl_bar.add_widget(self.cook_session_spinner)
        self.content_area.add_widget(ctrl_bar)
        self.content_area.add_widget(Widget(size_hint_y=None, height=dp(6) if is_mob else 10))
        
        main_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.cook_main_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(12) if is_mob else 15, padding=5)
        self.cook_main_layout.bind(minimum_height=self.cook_main_layout.setter('height'))
        
        main_scroll.add_widget(self.cook_main_layout)
        self.content_area.add_widget(main_scroll)
        
        self.refresh_cook_members_grid()

    def refresh_cook_members_grid(self):
        self.cook_main_layout.clear_widgets()
        COOK_FILE = 'Cook_Members_Database.xlsx'
        is_mob = (kivy_platform != 'win')
        import os
        from kivy.graphics import Color, Rectangle
        from kivy.uix.widget import Widget
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.label import Label
        from kivy.uix.button import Button
        from kivy.uix.image import Image
        from kivy.uix.spinner import Spinner

        current_session = self.cook_session_spinner.text.strip()

        master_form_box = BoxLayout(
            orientation='vertical' if is_mob else 'horizontal',
            size_hint_y=None,
            height=dp(625) if is_mob else 435,
            spacing=dp(12) if is_mob else 15,
            padding=5
        )

        left_form = GridLayout(
            cols=2,
            spacing=(dp(8), dp(8)) if is_mob else (12, 10),
            size_hint=(1, None) if is_mob else (0.60, 1),
            height=dp(450) if is_mob else 425,
            padding=5
        )
        cook_master_tabs_list = [self.cook_session_spinner]
        self.cook_fields = {}

        fields_config = [
            ('Name of MDM Cook', 'text', 'Enter Cook Name', None),
            ("Husband's Name", 'text', "Enter Husband's Name", None),
            ('Gender / Sex', 'spinner', ('Female', 'Male'), None),
            ('Date of Birth', 'text', 'DD-MM-YYYY', 10),
            ('Bank Account No', 'text', 'Max 16 Digits', 16),
            ('Bank Name', 'text', 'State Bank of India', None),
            ('Bank IFSC Code', 'text', '11 Digit IFSC', 11),
            ('Aadhar Number', 'text', '12 Digit Aadhar', 12),
            ('Mobile Number', 'text', '10 Digit Mobile', 10)
        ]

        for label_text, f_type, placeholder, char_limit in fields_config:
            lbl_c = Label(text=label_text, color=(0, 0, 0, 1), bold=True, font_size=sp(12.5) if is_mob else 13, halign='left', valign='middle')
            lbl_c.bind(size=lbl_c.setter('text_size'))
            left_form.add_widget(lbl_c)
            if f_type == 'spinner':
                default_v = placeholder[0] if isinstance(placeholder, tuple) else str(placeholder)
                spin = CustomSpinner(text=default_v, values=placeholder, size_hint_y=None, height=dp(42) if is_mob else 36)
                left_form.add_widget(spin); cook_master_tabs_list.append(spin)
                self.cook_fields[label_text] = spin
            else:
                only_dig = (label_text in ['Bank Account No', 'Aadhar Number', 'Mobile Number'])
                txt = CustomText(max_chars=char_limit, only_digits=only_dig, multiline=False, hint_text=placeholder, halign='center', size_hint_y=None, height=dp(42) if is_mob else 36)
                left_form.add_widget(txt); cook_master_tabs_list.append(txt)
                self.cook_fields[label_text] = txt

        right_photo_panel = BoxLayout(
            orientation='horizontal' if is_mob else 'vertical',
            size_hint=(1, None) if is_mob else (0.40, 1),
            height=dp(145) if is_mob else 340,
            padding=dp(8) if is_mob else 10,
            spacing=dp(12) if is_mob else 10
        )
        with right_photo_panel.canvas.before:
            Color(0.95, 0.96, 0.98, 1)
            right_photo_panel.rect = Rectangle(size=right_photo_panel.size, pos=right_photo_panel.pos)
        right_photo_panel.bind(size=lambda ins, val: setattr(right_photo_panel.rect, 'size', ins.size), pos=lambda ins, val: setattr(right_photo_panel.rect, 'pos', ins.pos))

        if not is_mob:
            right_photo_panel.add_widget(Label(text='📸 MDM COOK PHOTO CONTROLLER', font_size=13, bold=True, color=(0.05, 0.25, 0.45, 1), size_hint_y=None, height=25))

        self.cook_photo_widget = Image(source='', size_hint=(None, None), size=(dp(110), dp(132)) if is_mob else (110, 120), allow_stretch=True, keep_ratio=False, pos_hint={'center_x': 0.5, 'center_y': 0.5})
        right_photo_panel.add_widget(self.cook_photo_widget)
        self.cook_photo_path_str = ""

        def _get_cook_photo_path():
            os.makedirs('Cook_Photos', exist_ok=True)
            c_nm = self.cook_fields['Name of MDM Cook'].text.strip().replace(' ', '_')
            clean_c_nm = ''.join(c for c in c_nm if c.isalnum() or c == '_') or 'Cook'
            c_id = self.cook_fields['Aadhar Number'].text.strip() or self.cook_fields['Bank Account No'].text.strip()
            id_suffix = f"_{c_id[-4:]}" if len(c_id) >= 4 else (f"_{c_id}" if c_id else "")
            return os.path.abspath(os.path.join('Cook_Photos', f"Cook_{clean_c_nm}{id_suffix}.jpg"))
        def _resolve_cook_img(row_d):
            raw_p = str(row_d.get('Photo Path', '')).strip()
            if raw_p and raw_p.lower() not in ['nan', 'none']:
                if os.path.exists(raw_p):
                    return os.path.abspath(raw_p)
                base_f = os.path.basename(raw_p.replace('\\', '/'))
                for d_name in ['Cook_Photos', 'cook_photos', os.getcwd()]:
                    cand = os.path.join(d_name, base_f)
                    if os.path.exists(cand):
                        return os.path.abspath(cand)

            # यदि पाथ अलग डिवाइस का हो, तो रसोइये के नाम और आधार/खाता नंबर से Cook_Photos फ़ोल्डर में खोजें
            c_nm = ''.join(c for c in str(row_d.get('Cook Name', '')).strip().replace(' ', '_') if c.isalnum() or c == '_')
            if c_nm and os.path.exists('Cook_Photos'):
                for fn in os.listdir('Cook_Photos'):
                    if c_nm.lower() in fn.lower() and fn.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                        return os.path.abspath(os.path.join('Cook_Photos', fn))
            return ""

        btn_capture_live = Button(text="CAMERA" if is_mob else "📸 LIVE Snap Camera", font_size=sp(12) if is_mob else 11, bold=True, size_hint=(None, None) if is_mob else (1, None), width=dp(105), height=dp(38) if is_mob else 36, background_color=(0.1, 0.45, 0.65, 1))
        def local_snap_action(instance):
            dest_path = _get_cook_photo_path()
            if kivy_platform == 'win':
                try:
                    import cv2
                    cam = cv2.VideoCapture(0)
                    if not cam.isOpened():
                        raise Exception("Camera missing")
                    self.popup('Camera Guide', "LIVE WEBCAM ACTIVE!\n\n1. Look at camera\n2. Press 'SPACEBAR' to capture\n3. Press 'ESC' to exit")
                    captured_raw = ""
                    while True:
                        ret, frame = cam.read()
                        if not ret: break
                        cv2.imshow("COOK MEMBER LIVE PHOTO CAPTURE", frame)
                        k = cv2.waitKey(1)
                        if k % 256 == 27: break
                        elif k % 256 == 32:
                            captured_raw = dest_path + ".win_raw.jpg"
                            cv2.imwrite(captured_raw, frame)
                            break
                    cam.release(); cv2.destroyAllWindows()
                    if captured_raw and os.path.exists(captured_raw):
                        def _after_cook_crop(comp_p):
                            if os.path.exists(captured_raw):
                                try:
                                    os.remove(captured_raw)
                                except Exception:
                                    pass
                            self.cook_photo_path_str = comp_p
                            self.cook_photo_widget.source = comp_p
                            self.cook_photo_widget.reload()
                            btn_capture_live.text = "CAPTURED"
                            btn_capture_live.background_color = (0.02, 0.45, 0.2, 1)
                        open_passport_crop_popup(captured_raw, dest_path, _after_cook_crop)
                except Exception:
                    self.popup('Camera Error', 'Could not open live snapshot webcam feed!')
            else:
                def on_cook_cam_ok(fp):
                    self.cook_photo_path_str = fp
                    self.cook_photo_widget.source = fp
                    self.cook_photo_widget.reload()
                    btn_capture_live.text = "CAPTURED"
                    btn_capture_live.background_color = (0.02, 0.45, 0.2, 1)
                capture_mobile_camera_safe(dest_path, on_cook_cam_ok, self.popup)
        btn_capture_live.bind(on_press=local_snap_action)

        btn_browse_gallery = Button(text="GALLERY" if is_mob else "🖼️ BROWSE FROM GALLERY", font_size=sp(12) if is_mob else 11, bold=True, size_hint=(None, None) if is_mob else (1, None), width=dp(105), height=dp(38) if is_mob else 36, background_color=(0.2, 0.2, 0.2, 1))
        def local_browse_action(instance):
            def on_cook_photo_picked(p_path):
                if p_path and os.path.exists(p_path):
                    try:
                        dest_path = _get_cook_photo_path()
                        comp_p = compress_image_under_30kb(p_path, dest_path, max_kb=28)
                        self.cook_photo_path_str = comp_p
                        self.cook_photo_widget.source = comp_p
                        self.cook_photo_widget.reload()
                        btn_browse_gallery.text = "ATTACHED"
                        btn_browse_gallery.background_color = (0.02, 0.45, 0.2, 1)
                    except Exception:
                        pass
            select_file_cross_platform("Select Cook Photo", [("Image Files", "*.png *.jpg *.jpeg *.bmp")], on_cook_photo_picked)
        btn_browse_gallery.bind(on_press=local_browse_action)

        if is_mob:
            cam_btns_col = BoxLayout(orientation='vertical', spacing=dp(10), padding=(0, dp(12)))
            cam_btns_col.add_widget(btn_capture_live)
            cam_btns_col.add_widget(btn_browse_gallery)
            cam_btns_col.add_widget(BoxLayout())
            right_photo_panel.add_widget(cam_btns_col)
            master_form_box.add_widget(right_photo_panel)
            master_form_box.add_widget(left_form)
        else:
            right_photo_panel.add_widget(btn_capture_live)
            right_photo_panel.add_widget(btn_browse_gallery)
            right_photo_panel.add_widget(BoxLayout())
            master_form_box.add_widget(left_form)
            master_form_box.add_widget(right_photo_panel)

        self.cook_main_layout.add_widget(master_form_box)
        
        action_bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 46, spacing=dp(10) if is_mob else 12, padding=(dp(4), 0) if is_mob else (15, 0, 15, 0))
        if is_mob:
            action_bar.size_hint_x = None
            action_bar.bind(minimum_width=action_bar.setter('width'))

        def _make_cook_btn(btn_txt, bg_clr, mob_w):
            b = Button(
                text=btn_txt,
                background_normal='',
                background_color=bg_clr,
                bold=True,
                font_size=sp(12) if is_mob else 12,
                halign='center',
                valign='middle',
                size_hint_x=None if is_mob else 1,
                width=mob_w
            )
            b.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(8), ins.height - dp(4))))
            return b
        btn_save = _make_cook_btn('SAVE & ADD COOK', (0.02, 0.45, 0.2, 1), dp(165))
        btn_clear = _make_cook_btn('CLEAR FORM', (0.6, 0.1, 0.1, 1), dp(130))
        btn_print = _make_cook_btn('PRINT COOK REGISTER PDF', (0.85, 0.45, 0.0, 1), dp(175))
        btn_id_cook = _make_cook_btn('PRINT ID CARDS', (0.08, 0.42, 0.78, 1), dp(140))
        self.is_cook_update_mode_active = False
        self.target_update_account_no_key = ""

        def clear_cook_form_fields(instance=None):
            for field_w in self.cook_fields.values():
                if hasattr(field_w, 'text') and not isinstance(field_w, Spinner): field_w.text = ""
            self.cook_photo_path_str = ""
            self.cook_photo_widget.source = ""
            self.is_cook_update_mode_active = False
            self.target_update_account_no_key = ""
            btn_save.text = '💾 SAVE & ADD NEW COOK' if is_mob else '💾 SAVE & ADD NEW COOK RECORD'
            btn_save.background_color = (0.02, 0.45, 0.2, 1)
            btn_capture_live.text = "CAMERA" if is_mob else "📸 LIVE Snap Camera"
            btn_capture_live.background_color = (0.1, 0.45, 0.65, 1)
            btn_browse_gallery.text = "GALLERY" if is_mob else "🖼️ BROWSE FROM GALLERY"
            btn_browse_gallery.background_color = (0.2, 0.2, 0.2, 1)

        def save_or_update_cook_entry_to_database(instance):
            c_name = self.cook_fields['Name of MDM Cook'].text.strip()
            c_husb = self.cook_fields["Husband's Name"].text.strip()
            c_acc = self.cook_fields['Bank Account No'].text.strip()
            c_mob = self.cook_fields['Mobile Number'].text.strip()

            if not c_name: self.popup('Validation Error', 'Error: Cook Name cannot be blank!'); return
            if not c_acc: self.popup('Validation Error', 'Error: Bank Account Number is required!'); return
            if len(c_mob) != 10: self.popup('Validation Error', 'Error: Mobile Number must be 10 digits!'); return

            new_record = {
                'Session': current_session,
                'Cook Name': c_name.upper(),
                "Husband's Name": c_husb.upper(),
                'Gender': self.cook_fields['Gender / Sex'].text.strip(),
                'DOB': self.cook_fields['Date of Birth'].text.strip(),
                'Account No': c_acc,
                'Bank Name': self.cook_fields['Bank Name'].text.strip().upper(),
                'IFSC Code': self.cook_fields['Bank IFSC Code'].text.strip().upper(),
                'Aadhar No': self.cook_fields['Aadhar Number'].text.strip(),
                'Mobile No': c_mob,
                'Photo Path': self.cook_photo_path_str
            }
            if not new_record['Photo Path'] and os.path.exists(COOK_FILE):
                try:
                    df_chk_p = pd.read_excel(COOK_FILE, dtype=str)
                    for _, rc_p in df_chk_p.iterrows():
                        if str(rc_p.get('Account No', '')).strip().replace('.0', '') == c_acc:
                            old_p_val = str(rc_p.get('Photo Path', '')).strip()
                            if old_p_val and old_p_val.lower() not in ['nan', 'none']:
                                new_record['Photo Path'] = old_p_val
                            break
                except Exception:
                    pass
            try:
                df_new = pd.DataFrame([new_record])
                if not os.path.exists(COOK_FILE):
                    df_new.to_excel(COOK_FILE, index=False)
                else:
                    df_old = pd.read_excel(COOK_FILE, dtype=str)
                    acc_to_drop = str(self.target_update_account_no_key if self.is_cook_update_mode_active else c_acc).strip()
                    kept_rows = []
                    for _, r_old in df_old.iterrows():
                        r_s = str(r_old.get('Session', '')).strip()
                        r_a = str(r_old.get('Account No', '')).strip().replace('.0', '')
                        if not (r_s == current_session and r_a == acc_to_drop):
                            kept_rows.append(dict(r_old))
                    cleaned_old = pd.DataFrame(kept_rows, columns=list(new_record.keys()))
                    pd.concat([cleaned_old, df_new], ignore_index=True).to_excel(COOK_FILE, index=False)

                msg = f"Cook '{c_name}' successfully UPDATED!" if self.is_cook_update_mode_active else f"Cook '{c_name}' successfully SAVED!"
                self.popup('Success', msg)
                clear_cook_form_fields(); self.refresh_cook_members_grid()
            except Exception as e:
                self.popup('Failed', f"Storage Blocked: {str(e)}")

        btn_save.bind(on_press=save_or_update_cook_entry_to_database)
        btn_clear.bind(on_press=clear_cook_form_fields)
        btn_print.bind(on_press=lambda x: self.generate_cook_report_pdf())
        btn_id_cook.bind(on_press=lambda x: self.generate_role_id_cards_pdf('cook'))

        action_bar.add_widget(btn_save); cook_master_tabs_list.append(btn_save)
        action_bar.add_widget(btn_clear); cook_master_tabs_list.append(btn_clear)
        action_bar.add_widget(btn_print); cook_master_tabs_list.append(btn_print)
        action_bar.add_widget(btn_id_cook); cook_master_tabs_list.append(btn_id_cook)

        if is_mob:
            act_c_scroll = ScrollView(size_hint=(1, None), height=dp(52), do_scroll_x=True, do_scroll_y=False)
            act_c_scroll.add_widget(action_bar)
            self.cook_main_layout.add_widget(act_c_scroll)
        else:
            self.cook_main_layout.add_widget(action_bar)

        self.cook_main_layout.add_widget(Widget(size_hint_y=None, height=dp(14) if is_mob else 12))
        lbl_list = Label(text='LIVE REGISTERED MDM COOK LIST (Tap Row to Edit)', font_size=sp(13.5) if is_mob else 13.5, bold=True, color=(0.05, 0.25, 0.45, 1), size_hint_y=None, height=dp(30) if is_mob else 25, halign='left')
        lbl_list.bind(size=lbl_list.setter('text_size'))
        self.cook_main_layout.add_widget(lbl_list)

        table_scroll = ScrollView(size_hint=(1, None), height=dp(290) if is_mob else 280, do_scroll_x=True, do_scroll_y=True)
        grid_table = GridLayout(cols=12, spacing=(1, 1), size_hint_x=None, size_hint_y=None, padding=2)
        grid_table.bind(minimum_height=grid_table.setter('height'))
        col_w = [dp(48), dp(150), dp(150), dp(75), dp(95), dp(140), dp(125), dp(105), dp(125), dp(105), dp(72), dp(60)] if is_mob else [40, 120, 120, 58, 78, 122, 100, 88, 108, 88, 73, 60]
        grid_table.width = sum(col_w)
        for i, w_slot in enumerate(col_w):
            grid_table.cols_minimum[i] = w_slot

        with grid_table.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            grid_table.rect = Rectangle(size=grid_table.size, pos=grid_table.pos)
        grid_table.bind(size=lambda ins, val: setattr(grid_table.rect, 'size', ins.size), pos=lambda ins, val: setattr(grid_table.rect, 'pos', ins.pos))

        def make_hdr_cell(txt, col_idx):
            lbl = Label(text=txt, color=(1, 1, 1, 1), bold=True, font_size=sp(11.5) if is_mob else 11, size_hint_x=None, width=col_w[col_idx], size_hint_y=None, height=dp(40) if is_mob else 34, halign='center', valign='middle')
            with lbl.canvas.before:
                Color(0.05, 0.25, 0.45, 1)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            return lbl

        hdrs = ['S.No', 'Name of Cook', "Husband's Name", 'Gender', 'D.O.B', 'Account Number', 'Bank Name', 'IFSC Code', 'Aadhar Number', 'Mobile No', 'Photo', 'Action']
        for i, h in enumerate(hdrs):
            grid_table.add_widget(make_hdr_cell(h, i))

        def select_cook_row_for_update_logic(row_data_dict):
            self.cook_fields['Name of MDM Cook'].text = str(row_data_dict.get('Cook Name', '')).replace('nan', '').strip()
            self.cook_fields["Husband's Name"].text = str(row_data_dict.get("Husband's Name", '')).replace('nan', '').strip()
            self.cook_fields['Gender / Sex'].text = str(row_data_dict.get('Gender', 'Female')).replace('nan', 'Female').strip()
            self.cook_fields['Date of Birth'].text = str(row_data_dict.get('DOB', '')).replace('nan', '').strip()
            self.cook_fields['Bank Account No'].text = str(row_data_dict.get('Account No', '')).replace('nan', '').strip()
            self.cook_fields['Bank Name'].text = str(row_data_dict.get('Bank Name', '')).replace('nan', '').strip()
            self.cook_fields['Bank IFSC Code'].text = str(row_data_dict.get('IFSC Code', '')).replace('nan', '').strip()
            self.cook_fields['Aadhar Number'].text = str(row_data_dict.get('Aadhar No', '')).replace('nan', '').strip()
            self.cook_fields['Mobile Number'].text = str(row_data_dict.get('Mobile No', '')).replace('nan', '').strip()

            raw_p = str(row_data_dict.get('Photo Path', '')).strip()
            p_path = _resolve_cook_img(row_data_dict)
            if p_path and os.path.exists(p_path):
                self.cook_photo_path_str = p_path
                self.cook_photo_widget.source = p_path
                self.cook_photo_widget.reload()
            else:
                self.cook_photo_path_str = ""
                self.cook_photo_widget.source = ""

            if p_path and os.path.exists(p_path):
                self.cook_photo_path_str = p_path
                self.cook_photo_widget.source = p_path
                self.cook_photo_widget.reload()
            else:
                self.cook_photo_path_str = ""
                self.cook_photo_widget.source = ""

            self.is_cook_update_mode_active = True
            self.target_update_account_no_key = str(row_data_dict.get('Account No', '')).strip()
            btn_save.text = '🆙 UPDATE COOK RECORD' if is_mob else '🆙 UPDATE EXISTING COOK RECORD'
            btn_save.background_color = (0.1, 0.35, 0.7, 1)

        def make_clickable_data_cell(txt, bg_c, col_idx, row_full_data_dict, is_bold=False):
            lbl = Button(text=txt, color=(0, 0, 0, 1), bold=is_bold, font_size=sp(12) if is_mob else 11.5, size_hint_x=None, width=col_w[col_idx], size_hint_y=None, height=dp(84) if is_mob else 76, background_normal='', background_down='')
            with lbl.canvas.before:
                Color(*bg_c)
                lbl.rect = Rectangle(size=lbl.size, pos=lbl.pos)
            lbl.bind(size=lambda ins, val: setattr(lbl.rect, 'size', ins.size), pos=lambda ins, val: setattr(lbl.rect, 'pos', ins.pos))
            lbl.bind(on_press=lambda x: select_cook_row_for_update_logic(row_full_data_dict))
            return lbl

        if os.path.exists(COOK_FILE):
            try:
                df_db = pd.read_excel(COOK_FILE, dtype=str)
                valid_c_sessions = {current_session}
                if current_session in ['2026-2027', '2026-2028']:
                    valid_c_sessions.update(['2026-2027', '2026-2028', '2026-27', '2026-28', ''])

                raw_records = []
                for _, r_c in df_db.iterrows():
                    r_sess = str(r_c.get('Session', '')).strip()
                    if r_sess.lower() in ['nan', 'none']:
                        r_sess = ''
                    if r_sess in valid_c_sessions:
                        raw_records.append(dict(r_c))

                def delete_cook_row(target_acc, row_num_idx):
                    try:
                        df_old = pd.read_excel(COOK_FILE, dtype=str)
                        kept_rows = []
                        for idx_o, r_o in df_old.iterrows():
                            r_s = str(r_o.get('Session', '')).strip()
                            r_a = str(r_o.get('Account No', '')).strip().replace('.0', '')
                            if target_acc and str(target_acc).strip() not in ['', 'nan']:
                                if not (r_s == current_session and r_a == str(target_acc).strip()):
                                    kept_rows.append(dict(r_o))
                            else:
                                if idx_o != row_num_idx:
                                    kept_rows.append(dict(r_o))
                        pd.DataFrame(kept_rows, columns=df_old.columns).to_excel(COOK_FILE, index=False)
                        self.popup('Purged', 'Cook Record deleted safely!')
                        clear_cook_form_fields()
                        self.refresh_cook_members_grid()
                    except Exception as ex:
                        self.popup('Error', f"Purge Blocked: {str(ex)}")

                for r_idx, row in enumerate(raw_records):
                    c_bg = (0.98, 0.98, 0.98, 1) if r_idx % 2 == 0 else (0.92, 0.94, 0.96, 1)

                    def clean_cell_text(val):
                        s = str(val).strip()
                        return "" if (s in ['None', 'nan', 'NaN'] or not s) else s

                    grid_table.add_widget(make_clickable_data_cell(str(r_idx + 1), c_bg, 0, row, is_bold=True))
                    grid_table.add_widget(make_clickable_data_cell(clean_cell_text(row.get('Cook Name', '')), c_bg, 1, row, is_bold=True))
                    grid_table.add_widget(make_clickable_data_cell(clean_cell_text(row.get("Husband's Name", '')), c_bg, 2, row))
                    grid_table.add_widget(make_clickable_data_cell(clean_cell_text(row.get('Gender', 'Female')), c_bg, 3, row))
                    grid_table.add_widget(make_clickable_data_cell(clean_cell_text(row.get('DOB', '')), c_bg, 4, row))
                    grid_table.add_widget(make_clickable_data_cell(clean_cell_text(row.get('Account No', '')), c_bg, 5, row))
                    grid_table.add_widget(make_clickable_data_cell(clean_cell_text(row.get('Bank Name', '')), c_bg, 6, row))
                    grid_table.add_widget(make_clickable_data_cell(clean_cell_text(row.get('IFSC Code', '')), c_bg, 7, row))
                    grid_table.add_widget(make_clickable_data_cell(clean_cell_text(row.get('Aadhar No', '')), c_bg, 8, row))
                    grid_table.add_widget(make_clickable_data_cell(clean_cell_text(row.get('Mobile No', '')), c_bg, 9, row))

                    photo_cell = BoxLayout(size_hint_x=None, width=col_w[10], size_hint_y=None, height=dp(84) if is_mob else 76, padding=dp(3))
                    with photo_cell.canvas.before:
                        Color(*c_bg)
                        photo_cell.rect = Rectangle(size=photo_cell.size, pos=photo_cell.pos)
                    photo_cell.bind(size=lambda ins, val: setattr(photo_cell.rect, 'size', ins.size), pos=lambda ins, val: setattr(photo_cell.rect, 'pos', ins.pos))

                    p_pth = _resolve_cook_img(row)
                    if p_pth and os.path.exists(p_pth):
                        im_thumb = Image(source=p_pth, allow_stretch=True, keep_ratio=False, nocache=True)
                        im_thumb.reload()
                        photo_cell.add_widget(im_thumb)
                    else:
                        photo_cell.add_widget(Label(text='No Pic', color=(0.4, 0.4, 0.4, 1), font_size=sp(10) if is_mob else 10))
                    grid_table.add_widget(photo_cell)

                    btn_cell = BoxLayout(size_hint_x=None, width=col_w[11], size_hint_y=None, height=dp(84) if is_mob else 76, padding=dp(6))
                    with btn_cell.canvas.before:
                        Color(*c_bg)
                        btn_cell.rect = Rectangle(size=btn_cell.size, pos=btn_cell.pos)
                    btn_cell.bind(size=lambda ins, val: setattr(btn_cell.rect, 'size', ins.size), pos=lambda ins, val: setattr(btn_cell.rect, 'pos', ins.pos))

                    curr_acc_number = clean_cell_text(row.get('Account No', ''))
                    btn_del = Button(text='🗑', background_color=(0.7, 0.1, 0.1, 1), font_size=sp(13) if is_mob else 11, bold=True)
                    btn_del.bind(on_press=lambda instance, acc=curr_acc_number, idx=r_idx: delete_cook_row(acc, idx))

                    btn_cell.add_widget(btn_del)
                    grid_table.add_widget(btn_cell)
            except Exception:
                pass

        table_scroll.add_widget(grid_table)
        self.cook_main_layout.add_widget(table_scroll)

        self.cook_popup_focus_index = 0
        self.cook_seq = cook_master_tabs_list
        
        def update_cook_local_widget_colors():
            for w in self.cook_seq:
                w_type = str(type(w))
                if ('CustomText' in w_type or 'TextInput' in w_type) and hasattr(w, 'background_color'):
                    w.background_color = (1, 1, 1, 1)
                if hasattr(w, 'set_visual_focus'):
                    w.set_visual_focus(False)
                elif hasattr(w, 'state'):
                    w.state = 'normal'
                if ('Spinner' in str(type(w)) or 'CustomSpinner' in str(type(w))) and hasattr(w, 'dismiss'):
                    w.dismiss()
                    w.is_open = False
            if self.cook_popup_focus_index < len(self.cook_seq):
                target_w = self.cook_seq[self.cook_popup_focus_index]
                target_type = str(type(target_w))
                if hasattr(target_w, 'set_visual_focus'): target_w.set_visual_focus(True)
                if 'CustomText' in target_type or 'TextInput' in target_type:
                    target_w.background_color = (0.9, 1.0, 0.9, 1)
                    target_w.focus = True
                elif 'Button' in target_type: 
                    target_w.state = 'down'

        def cook_local_keyboard_hook(window_instance, key, scancode, codepoint, modifiers):
            if self.current_view != 'cook_details': return False
            num_w = len(self.cook_seq)
            current_w = self.cook_seq[self.cook_popup_focus_index] if self.cook_popup_focus_index < num_w else None
            
            if key in (273, 274, 275, 276):
                if current_w and ('CustomSpinner' in str(type(current_w)) or 'Spinner' in str(type(current_w))):
                    vals = current_w.values
                    s_idx = vals.index(current_w.text) if current_w.text in vals else -1
                    shift_val = -1 if key in (273, 276) else 1
                    current_w.text = vals[(s_idx + shift_val) % len(vals)]
                    return True
                shift = -1 if key in (273, 276) else 1
                self.cook_popup_focus_index = (self.cook_popup_focus_index + shift) % num_w
                update_cook_local_widget_colors(); return True
                
            elif key in (9, 13, 271):
                if current_w and ('Button' in str(type(current_w))):
                    current_w.state = 'normal'
                    if key in (13, 271): current_w.trigger_action(); return True
                shift = -1 if 'shift' in modifiers else 1
                self.cook_popup_focus_index = (self.cook_popup_focus_index + shift) % num_w
                update_cook_local_widget_colors(); return True
            return False

        from kivy.core.window import Window
        Window.bind(on_key_down=cook_local_keyboard_hook)
        from kivy.clock import Clock
        Clock.schedule_once(lambda dt: update_cook_local_widget_colors(), 0.05)

    def action_save_cook_members_data(self, instance):
        COOK_FILE = 'Cook_Members_Database.xlsx'
        import os
        current_session = self.cook_session_spinner.text.strip()
        cook_records = []
        try:
            for s_no, (in_n, in_g, in_d, in_a, in_b, in_i, in_aa, in_m) in self.cook_inputs_map.items():
                cook_records.append({
                    'Session': current_session, 'S.No.': s_no, 'Cook Name': in_n.text.strip(),
                    'Gender': in_g.text.strip() if hasattr(in_g, 'text') else str(in_g),
                    'DOB': in_d.text.strip(), 'Account No': in_a.text.strip(),
                    'Bank Name': in_b.text.strip(), 'IFSC Code': in_i.text.strip(),
                    'Aadhar No': in_aa.text.strip(), 'Mobile No': in_m.text.strip(),
                    'Photo Path': self.cook_photo_paths_map.get(s_no, "")
                })
            new_df = pd.DataFrame(cook_records)
            if not os.path.exists(COOK_FILE): new_df.to_excel(COOK_FILE, index=False)
            else:
                old_df = pd.read_excel(COOK_FILE, dtype=str)
                kept_rows = [dict(r_o) for _, r_o in old_df.iterrows() if str(r_o.get('Session', '')).strip() != current_session]
                cleaned_old = pd.DataFrame(kept_rows, columns=old_df.columns)
                pd.concat([cleaned_old, new_df], ignore_index=True).to_excel(COOK_FILE, index=False)
            self.popup('Success', f'MDM Cook Committee details safely saved for Session {current_session}!')
            self.refresh_cook_members_grid()
        except Exception as e: self.popup('Storage Failed', str(e))

    # 🖨️ 🍱 [मास्टर पीडीएफ प्रिंटर - Windows + Android क्रॉस-प्लेटफ़ॉर्म]
    def generate_cook_report_pdf(self):
        import os
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer, Image
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors

        current_session = self.cook_session_spinner.text.strip()
        COOK_FILE = 'Cook_Members_Database.xlsx'

        if not os.path.exists(COOK_FILE):
            self.popup('Alert', 'Cook Database is empty! Please save data first.'); return

        try:
            df = pd.read_excel(COOK_FILE, dtype=str)
            filtered_rows = [dict(r_c) for _, r_c in df.iterrows() if str(r_c.get('Session', '')).strip() == current_session]
            if not filtered_rows:
                self.popup('No Data', 'No records found.'); return

            out_pdf_name = f"MDM_Cook_Helpers_Report_{current_session.replace('-','_')}.pdf"
            doc_pdf = SimpleDocTemplate(out_pdf_name, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=20)
            pdf_story = []

            BROWN_THEME = colors.HexColor("#7A3E00"); LIGHT_GOLD = colors.HexColor("#FFF8E7")
            h_main = ParagraphStyle('H_M_C', fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=BROWN_THEME, alignment=1)
            h_sub = ParagraphStyle('H_S_C', fontName='Helvetica-Bold', fontSize=11, leading=15, textColor=colors.black, alignment=1)
            th_style = ParagraphStyle('T_H_C', fontName='Helvetica-Bold', fontSize=8, leading=11, textColor=colors.white, alignment=1)
            td_bold = ParagraphStyle('T_D_B_C', fontName='Helvetica-Bold', fontSize=8, leading=11, textColor=colors.black, alignment=1)
            td_norm = ParagraphStyle('T_D_N_C', fontName='Helvetica', fontSize=8, leading=11, textColor=colors.black, alignment=1)

            pdf_story.append(Spacer(1, 12))
            pdf_story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_main))
            pdf_story.append(Paragraph(f"<b>MID-DAY MEAL (MDM) COOK-CUM-HELPERS OFFICIAL PASSPORT REGISTER<br/>ACADEMIC SESSION: {current_session}</b>", h_sub))
            pdf_story.append(Spacer(1, 15))

            reg_headers = [
                Paragraph("<b>S.No.</b>", th_style),
                Paragraph("<b>COOK NAME</b>", th_style),
                Paragraph("<b>HUSBAND'S NAME</b>", th_style),
                Paragraph("<b>GENDER</b>", th_style),
                Paragraph("<b>D.O.B.</b>", th_style),
                Paragraph("<b>ACCOUNT NO</b>", th_style),
                Paragraph("<b>BANK NAME</b>", th_style),
                Paragraph("<b>IFSC CODE</b>", th_style),
                Paragraph("<b>AADHAR NO.</b>", th_style),
                Paragraph("<b>MOBILE NO.</b>", th_style),
                Paragraph("<b>PHOTO</b>", th_style)
            ]
            reg_table_rows = [reg_headers]

            for idx, r in enumerate(filtered_rows, start=1):
                raw_mob = str(r.get('Mobile No', '')).strip().split('.')[0].strip()
                raw_adh = str(r.get('Aadhar No', '')).strip().split('.')[0].strip()
                raw_acc = str(r.get('Account No', '')).strip().split('.')[0].strip()

                if raw_mob in ['', 'nan', 'None']: raw_mob = '---'
                if raw_adh in ['', 'nan', 'None']: raw_adh = '---'
                if raw_acc in ['', 'nan', 'None']: raw_acc = '---'

                husb_nm = str(r.get("Husband's Name", '')).strip().upper()
                if husb_nm in ['', 'NAN', 'NONE']: husb_nm = '---'

                raw_p = str(r.get('Photo Path', '')).strip()
                p_path = ""
                if raw_p and raw_p.lower() not in ['nan', 'none']:
                    if os.path.exists(raw_p):
                        p_path = raw_p
                    else:
                        base_fn = os.path.basename(raw_p.replace('\\', '/'))
                        for f_dir in ['Cook_Photos', 'cook_photos', os.getcwd()]:
                            cand = os.path.join(f_dir, base_fn)
                            if os.path.exists(cand):
                                p_path = cand
                                break

                if not p_path and os.path.exists('Cook_Photos'):
                    c_nm = ''.join(c for c in str(r.get('Cook Name', '')).strip().replace(' ', '_') if c.isalnum() or c == '_')
                    if c_nm:
                        for fn in os.listdir('Cook_Photos'):
                            if c_nm.lower() in fn.lower() and fn.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                                p_path = os.path.join('Cook_Photos', fn)
                                break

                if p_path and os.path.exists(p_path):
                    try:
                        img_widget = Image(p_path, width=15*mm, height=20*mm)
                    except Exception:
                        img_widget = Paragraph("<i>No Pic</i>", td_norm)
                else:
                    img_widget = Paragraph("<i>No Pic</i>", td_norm)

                reg_table_rows.append([
                    Paragraph(str(idx), td_bold),
                    Paragraph(str(r.get('Cook Name', '')).strip().upper(), td_bold),
                    Paragraph(husb_nm, td_norm),
                    Paragraph(str(r.get('Gender', 'Female')).strip().upper(), td_norm),
                    Paragraph(str(r.get('DOB', '---')).strip(), td_norm),
                    Paragraph(raw_acc, td_norm),
                    Paragraph(str(r.get('Bank Name', '---')).strip().upper(), td_norm),
                    Paragraph(str(r.get('IFSC Code', '---')).strip().upper(), td_norm),
                    Paragraph(raw_adh, td_norm),
                    Paragraph(raw_mob, td_norm),
                    img_widget
                ])

            t_register = Table(reg_table_rows, colWidths=[28, 95, 95, 50, 58, 92, 85, 68, 92, 82, 65], repeatRows=1)
            t_style_rules = [
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor("#4A4A4A")),
                ('BOX', (0, 0), (-1, -1), 1.5, BROWN_THEME),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BACKGROUND', (0, 0), (-1, 0), BROWN_THEME),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5)
            ]
            for i in range(1, len(reg_table_rows)):
                if i % 2 == 0: t_style_rules.append(('BACKGROUND', (0, i), (-1, i), LIGHT_GOLD))
            t_register.setStyle(TableStyle(t_style_rules))
            pdf_story.append(t_register); pdf_story.append(Spacer(1, 35))

            w_sig_panel = 405
            t_sig = Table([[Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)], [Paragraph("MDM IN-CHARGE SIGNATURE", td_bold), Paragraph("HEADMASTER SEAL & SIGNATURE", td_bold)]], colWidths=[w_sig_panel, w_sig_panel])
            t_sig.setStyle(TableStyle([('GRID', (0, 0), (-1, -1), 0, colors.white), ('VALIGN', (0, 0), (-1, -1), 'BOTTOM'), ('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
            pdf_story.append(t_sig)

            def draw_cook_decorations(canvas, document):
                canvas.saveState()
                if os.path.exists(get_exe_safe_path("basic.png")): canvas.drawImage(get_exe_safe_path("basic.png"), 20, 525, width=50, height=48, mask='auto')
                logo_p = get_exe_safe_path('logo.png')
                if os.path.exists(logo_p):
                    canvas.drawImage(logo_p, 770, 525, width=50, height=48, mask='auto')
                    canvas.saveState(); canvas.setFillAlpha(0.04); canvas.drawImage(logo_p, 296, 145, width=250, height=250, mask='auto'); canvas.restoreState()
                canvas.restoreState()

            doc_pdf.build(pdf_story, onFirstPage=draw_cook_decorations)
            self.popup('Report Hub', f"MDM Cook Helpers Report Compiled Successfully!\nSaved: {out_pdf_name}")
            open_file_cross_platform(out_pdf_name)
        except Exception as ex:
            self.popup('Print Error', f"PDF Compilation Failed: {str(ex)}")

        # =========================================================================
    # 🎓 MASTER MODULE: TRANSFER CERTIFICATE (T.C.) WITH PHOTO & DUPLICATE ENGINE
    # =========================================================================
    def load_tc_view(self):
        self.content_area.clear_widgets()
        self.current_view = 'tc_module'
        self.tc_inputs = []
        self.tc_photo_path_str = ""
        is_mob = (kivy_platform != 'win')

        with self.content_area.canvas.before:
            Color(0.78, 0.78, 0.78, 1)
            self.tc_bg = Rectangle(size=self.content_area.size, pos=self.content_area.pos)
        self.content_area.bind(size=lambda ins, val: setattr(self.tc_bg, 'size', ins.size), pos=lambda ins, val: setattr(self.tc_bg, 'pos', ins.pos))

        lbl_tc = Label(text='TRANSFER CERTIFICATE (T.C.)', font_size=sp(18) if is_mob else 24, bold=True, color=(0, 0, 0, 1), size_hint_y=None, height=dp(36) if is_mob else 45, halign='center', valign='middle')
        lbl_tc.bind(size=lbl_tc.setter('text_size'))
        self.content_area.add_widget(lbl_tc)

        form_body = BoxLayout(orientation='vertical' if is_mob else 'horizontal', spacing=dp(8) if is_mob else 12, padding=(5, 5, 5, 5))

        # 📸 छात्र फोटो पैनल (मोबाइल पर ऊपर, कंप्यूटर पर दाईं तरफ)
        if is_mob:
            photo_panel = BoxLayout(orientation='horizontal', size_hint=(1, None), height=dp(135), padding=(dp(8), dp(4)), spacing=dp(12))
            self.tc_photo_widget = Image(source=get_exe_safe_path("logo.png") if os.path.exists(get_exe_safe_path("logo.png")) else '', size_hint=(None, None), size=(dp(100), dp(122)), allow_stretch=True, keep_ratio=False)
            photo_panel.add_widget(self.tc_photo_widget)

            cam_col = BoxLayout(orientation='vertical', spacing=dp(8), padding=(0, dp(8)))
            cam_col.add_widget(Label(text='STUDENT PHOTO (AUTO / UPLOAD)', font_size=sp(12), bold=True, color=(0, 0, 0, 1), size_hint_y=None, height=dp(22), halign='left'))
            b_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(38), spacing=dp(8))
            btn_tc_gal = CustomButton(text='GALLERY', size_hint_x=None, width=dp(95), background_color=(0.2, 0.2, 0.2, 1), bold=True)
            btn_tc_cam = CustomButton(text='CAMERA', size_hint_x=None, width=dp(95), background_color=(0, 0.4, 0.6, 1), bold=True)
            b_row.add_widget(btn_tc_gal); b_row.add_widget(btn_tc_cam)
            cam_col.add_widget(b_row)
            cam_col.add_widget(BoxLayout())
            photo_panel.add_widget(cam_col)
        else:
            photo_panel = BoxLayout(orientation='vertical', size_hint_x=0.24, padding=(8, 15, 8, 10), spacing=8)
            photo_panel.add_widget(Label(text='STUDENT T.C. PHOTO', font_size=13, bold=True, color=(0, 0, 0, 1), size_hint_y=None, height=22))
            self.tc_photo_widget = Image(source=get_exe_safe_path("logo.png") if os.path.exists(get_exe_safe_path("logo.png")) else '', size_hint=(None, None), size=(150, 175), pos_hint={'center_x': 0.5}, allow_stretch=True, keep_ratio=False)
            photo_panel.add_widget(self.tc_photo_widget)
            b_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=38, spacing=5)
            btn_tc_gal = CustomButton(text='BROWSE', font_size=10, background_color=(0.2, 0.2, 0.2, 1), bold=True)
            btn_tc_cam = CustomButton(text='CAMERA', font_size=10, background_color=(0, 0.4, 0.6, 1), bold=True)
            b_row.add_widget(btn_tc_gal); b_row.add_widget(btn_tc_cam)
            photo_panel.add_widget(b_row)
            photo_panel.add_widget(BoxLayout())

        def _get_tc_photo_dest():
            os.makedirs(PHOTO_DIR, exist_ok=True)
            sr_v = self.tc_fields['ADMISSION NUMBER (SR NO)'].text.strip().replace('.0', '') if 'ADMISSION NUMBER (SR NO)' in self.tc_fields else ''
            nm_v = self.tc_fields["STUDENT'S NAME"].text.strip().replace(' ', '_') if "STUDENT'S NAME" in self.tc_fields else ''
            clean_n = ''.join(c for c in nm_v if c.isalnum() or c == '_')
            fname = f"{sr_v}.jpg" if sr_v else (f"TC_{clean_n}.jpg" if clean_n else "tc_temp.jpg")
            return os.path.abspath(os.path.join(PHOTO_DIR, fname))

        def _apply_tc_photo(fp):
            if fp and os.path.exists(fp):
                self.tc_photo_path_str = fp
                self.tc_photo_widget.source = fp
                self.tc_photo_widget.reload()

        def on_tc_gallery_click(ins):
            def _picked(fp):
                if fp and os.path.exists(fp):
                    dest_p = _get_tc_photo_dest()
                    comp_p = compress_image_under_30kb(fp, dest_p, max_kb=28)
                    _apply_tc_photo(comp_p)
            select_file_cross_platform("Select Student Photo for T.C.", [("Image Files", "*.png *.jpg *.jpeg *.bmp")], _picked)

        def on_tc_camera_click(ins):
            dest_p = _get_tc_photo_dest()
            if kivy_platform == 'win':
                try:
                    import cv2
                    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                    ret, frame = cap.read()
                    if ret:
                        cv2.imwrite(dest_p, frame)
                        comp_p = compress_image_under_30kb(dest_p, dest_p, max_kb=28)
                        _apply_tc_photo(comp_p)
                    cap.release()
                except Exception as e:
                    self.popup('Camera Error', str(e))
            else:
                capture_mobile_camera_safe(dest_p, _apply_tc_photo, self.popup)

        btn_tc_gal.bind(on_press=on_tc_gallery_click)
        btn_tc_cam.bind(on_press=on_tc_camera_click)
        scroll = ScrollView(do_scroll_x=False, do_scroll_y=True, size_hint=(1, 1) if is_mob else (0.76, 1))
        grid = GridLayout(cols=1 if is_mob else 2, spacing=(dp(10), dp(10)) if is_mob else (20, 10), size_hint_y=None, padding=dp(6) if is_mob else 10)
        grid.bind(minimum_height=grid.setter('height'))

        self.tc_fields_list = [
            'ADMISSION NUMBER (SR NO)', 'TRANSFER CERTIFICATE NUMBER',
            'PEN NO', 'APAAR ID',
            "STUDENT'S NAME", 'DATE OF BIRTH (IN NUMBERS)',
            'DATE OF BIRTH (IN WORDS)', 'AADHAR NUMBER',
            "FATHER'S NAME", "MOTHER'S NAME",
            'CASTE', 'RELIGION',
            'OCCUPATION', 'ADDRESS',
            'PLACE', 'TEHSIL',
            'DISTRICT', 'DURATION OF RESIDENCE IN UP',
            'SCHOOL NAME', 'ADMISSION DATE',
            'LAST DATE OF SCHOOL', 'SCHOOL LEAVING DATE',
            'SCHOOL LEAVING REASON', 'HIGHEST EXAM PASSED',
            'EXAM PASSED DATE', 'LANGUAGE',
            'CHARACTER STATUS'
        ]
        self.tc_fields = {}

        for f in self.tc_fields_list:
            box = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(44) if is_mob else 36, spacing=5)
            lbl = Label(text=f, size_hint_x=0.44 if is_mob else 0.42, color=(0.12, 0.12, 0.12, 1), font_size=sp(12) if is_mob else 11, bold=True, halign='left', valign='middle')
            lbl.bind(size=lbl.setter('text_size'))
            box.add_widget(lbl)

            if f in ['CASTE', 'RELIGION', 'DURATION OF RESIDENCE IN UP', 'DISTRICT', 'TEHSIL', 'SCHOOL LEAVING REASON', 'CHARACTER STATUS', 'HIGHEST EXAM PASSED', 'LANGUAGE', 'OCCUPATION']:
                vals = ['General', 'OBC', 'SC', 'ST'] if f == 'CASTE' else ['Hindu', 'Muslim', 'Sikh', 'Christian']
                if f == 'DURATION OF RESIDENCE IN UP': vals = ['By Birth', '1 Year', '2 Years', '5 Years', '10 Years']
                if f == 'CHARACTER STATUS': vals = ['Good', 'Excellent', 'Satisfactory']
                if f == 'LANGUAGE': vals = ['Hindi', 'English']
                if f == 'SCHOOL LEAVING REASON': vals = ['Class 5th Passed', 'Admission in Other School', 'Moved to Other Place']
                if f == 'HIGHEST EXAM PASSED': vals = ['Class 1st Passed', 'Class 2nd Passed', 'Class 3rd Passed', 'Class 4th Passed', 'Class 5th Passed']
                if f == 'OCCUPATION': vals = ['Agriculture', 'Labourer Work', 'Govt. Job', 'Private Job']
                if f == 'DISTRICT': vals = ['Budaun', 'Bareilly', 'Moradabad', 'Aligarh', 'Lucknow', 'Kanpur']
                if f == 'TEHSIL': vals = ['Budaun', 'Bisauli', 'Dataganj', 'Bilsi', 'Sahaswan']

                spin = CustomSpinner(text=vals[0], values=vals, size_hint_x=0.56 if is_mob else 0.58)
                if f == 'DISTRICT':
                    def sync_tehsils(instance, text):
                        if text == 'Budaun': self.tc_fields['TEHSIL'].values = ['Bisauli', 'Budaun', 'Dataganj', 'Bilsi', 'Sahaswan']; self.tc_fields['TEHSIL'].text = 'Budaun'
                        elif text == 'Bareilly': self.tc_fields['TEHSIL'].values = ['Aonla', 'Bareilly', 'Baheri', 'Faridpur']; self.tc_fields['TEHSIL'].text = 'Bareilly'
                        else: self.tc_fields['TEHSIL'].values = ['Sadar']; self.tc_fields['TEHSIL'].text = 'Sadar'
                    spin.bind(text=sync_tehsils)

                self.tc_fields[f] = spin; box.add_widget(spin); self.tc_inputs.append(spin)
            else:
                limit, only_dig = None, False
                if f in ['ADMISSION NUMBER (SR NO)', 'PEN NO', 'APAAR ID']: only_dig = True
                if f == 'AADHAR NUMBER': limit = 12; only_dig = True

                if f in ['DATE OF BIRTH (IN NUMBERS)', 'ADMISSION DATE', 'LAST DATE OF SCHOOL', 'SCHOOL LEAVING DATE', 'EXAM PASSED DATE']:
                    db_box = BoxLayout(orientation='horizontal', size_hint_x=0.56 if is_mob else 0.58, spacing=3)
                    txt = CustomText(max_chars=10, hint_text='DD-MM-YYYY', multiline=False, size_hint_x=0.78 if is_mob else 0.80)
                    if f == 'DATE OF BIRTH (IN NUMBERS)':
                        def auto_tc_words_converter(instance, value):
                            clean = value.replace('-', '').replace('/', '').replace('.', '').strip()
                            if len(clean) == 8:
                                self.tc_fields['DATE OF BIRTH (IN WORDS)'].text = date_to_words_eng(clean)
                        txt.bind(text=auto_tc_words_converter)
                    btn_cal = Button(text='📅', size_hint_x=0.22 if is_mob else 0.20, background_color=(0.02, 0.45, 0.2, 1))
                    btn_cal.bind(on_press=lambda instance, target=txt: self.open_staff_calendar_popup(target))
                    db_box.add_widget(txt); db_box.add_widget(btn_cal)
                    self.tc_fields[f] = txt; self.tc_inputs.append(txt); box.add_widget(db_box)
                else:
                    read_only_flag = True if 'WORDS' in f else False
                    txt = CustomText(max_chars=limit, only_digits=only_dig, multiline=False, size_hint_x=0.56 if is_mob else 0.58, readonly=read_only_flag)
                    if f == 'SCHOOL NAME': txt.text = 'PRIMARY SCHOOL PANAUTA'
                    elif f == 'PLACE': txt.text = 'PANAUTA'
                    if f == 'ADMISSION NUMBER (SR NO)':
                        def trigger_student_lookup(instance, value):
                            s_id = value.strip()
                            if s_id and os.path.exists(EXCEL_FILE):
                                try:
                                    students_list = self._get_fast_excel_records(EXCEL_FILE) if hasattr(self, '_get_fast_excel_records') else []
                                    if not students_list:
                                        df = pd.read_excel(EXCEL_FILE, dtype=str)
                                        students_list = [dict(r) for _, r in df.iterrows()]
                                    matched_row = next((r for r in students_list if str(r.get('SR NO', '')).strip().replace('.0', '') == str(s_id)), None)
                                    if matched_row:
                                        mappings = {
                                            "STUDENT'S NAME": "NAME",
                                            "FATHER'S NAME": "FATHER'S NAME",
                                            "MOTHER'S NAME": "MOTHER'S NAME",
                                            "AADHAR NUMBER": "ST Aadhaar NO",
                                            "ADDRESS": "ADDRESS",
                                            "CASTE": "CATEGORY",
                                            "RELIGION": "RELIGION",
                                            "OCCUPATION": "OCCUPATION",
                                            "PEN NO": "PEN NO",
                                            "APAAR ID": "APAAR ID",
                                            "DATE OF BIRTH (IN NUMBERS)": "DATE OF BIRTH (DDMMYYYY)",
                                            "ADMISSION DATE": "ADMISSION DATE"
                                        }
                                        for tc_f, excel_f in mappings.items():
                                            val = str(matched_row.get(excel_f, '')).strip()
                                            if val.endswith('.0'): val = val[:-2]
                                            if val.lower() in ['nan', 'none']: val = ""
                                            if tc_f in ["DATE OF BIRTH (IN NUMBERS)", "ADMISSION DATE"] and val:
                                                c_dt = val.replace('-', '').replace('/', '').strip()
                                                if len(c_dt) == 8:
                                                    val = f"{c_dt[0:2]}-{c_dt[2:4]}-{c_dt[4:8]}"
                                                elif len(c_dt) == 7:
                                                    val = f"0{c_dt[0]}-{c_dt[1:3]}-{c_dt[3:7]}"
                                            if tc_f in self.tc_fields and val:
                                                self.tc_fields[tc_f].text = val
                                            if tc_f == "DATE OF BIRTH (IN NUMBERS)" and val:
                                                clean_d = val.replace('-', '').strip()
                                                if len(clean_d) == 8:
                                                    self.tc_fields["DATE OF BIRTH (IN WORDS)"].text = date_to_words_eng(clean_d)
                                        excel_photo_p = str(matched_row.get('PHOTO', matched_row.get('PHOTO PATH', ''))).strip()
                                        if excel_photo_p.lower() in ['nan', 'none']:
                                            excel_photo_p = ""
                                        self._load_tc_student_photo(s_id, excel_photo_p)
                                except Exception as e:
                                    print("TC Lookup Log:", str(e))
                        txt.bind(text=trigger_student_lookup)
                    self.tc_fields[f] = txt; box.add_widget(txt); self.tc_inputs.append(txt)
            grid.add_widget(box)

        scroll.add_widget(grid)
        if is_mob:
            form_body.add_widget(photo_panel)
            form_body.add_widget(scroll)
        else:
            form_body.add_widget(scroll)
            form_body.add_widget(photo_panel)
        self.content_area.add_widget(form_body)
        # --- 🎛️ निचला बटन पैनल (T.C. ISSUED बटन सहित) ---
        al = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 48, spacing=8, padding=(0, 5, 0, 0))
        if is_mob:
            al.size_hint_x = None
            al.bind(minimum_width=al.setter('width'))

        self.btn_issue_tc = CustomButton(text='✅ T.C. ISSUED', background_color=(0.02, 0.55, 0.15, 1), bold=True, font_size=11, size_hint_x=None if is_mob else 1, width=dp(125))
        self.btn_issue_tc.bind(on_press=self.issue_tc_master_action)

        self.btn_save_tc = CustomButton(text='ADD/SAVE', background_color=(1, 0, 0, 1), bold=True, font_size=11, size_hint_x=None if is_mob else 1, width=dp(115))
        self.btn_save_tc.bind(on_press=self.save_tc_data_action)

        self.btn_search_tc = CustomButton(text='SEARCH', background_color=(1, 0, 1, 1), bold=True, font_size=11, size_hint_x=None if is_mob else 1, width=dp(110))
        self.btn_search_tc.bind(on_press=self.search_tc_data_action)

        self.btn_update_tc = CustomButton(text='UPDATE', background_color=(1, 1, 0, 1), bold=True, color=(0, 0, 0, 1), font_size=11, size_hint_x=None if is_mob else 1, width=dp(110))
        self.btn_update_tc.bind(on_press=self.update_tc_data_action)

        self.btn_delete_tc = CustomButton(text='DELETE', background_color=(0, 0.8, 0.8, 1), bold=True, color=(0, 0, 0, 1), font_size=11, size_hint_x=None if is_mob else 1, width=dp(105))
        self.btn_delete_tc.bind(on_press=self.delete_tc_data_action)

        self.btn_print_tc = CustomButton(text='PRINT', background_color=(0.1, 0.3, 0.1, 1), bold=True, font_size=11, size_hint_x=None if is_mob else 1, width=dp(100))
        self.btn_print_tc.bind(on_press=lambda x: self.generate_tc_pdf_report(x, is_duplicate=False))

        self.btn_download_tc_fmt = CustomButton(text='📥 DOWNLOAD FORMAT', background_color=(0.45, 0.45, 0.45, 1), bold=True, font_size=10.5, size_hint_x=None if is_mob else 1, width=dp(145))
        self.btn_download_tc_fmt.bind(on_press=self.action_download_tc_excel_format)

        self.btn_upload_tc_excel = CustomButton(text='📤 UPLOAD FROM EXCEL', background_color=(0.35, 0.05, 0.55, 1), bold=True, font_size=10.5, size_hint_x=None if is_mob else 1, width=dp(155))
        self.btn_upload_tc_excel.bind(on_press=self.action_upload_tc_excel_database)

        for b_tc in [self.btn_issue_tc, self.btn_save_tc, self.btn_search_tc, self.btn_update_tc, self.btn_delete_tc, self.btn_print_tc, self.btn_download_tc_fmt, self.btn_upload_tc_excel]:
            al.add_widget(b_tc)

        if is_mob:
            tc_btn_scroll = ScrollView(size_hint=(1, None), height=dp(52), do_scroll_x=True, do_scroll_y=False)
            tc_btn_scroll.add_widget(al)
            self.content_area.add_widget(tc_btn_scroll)
        else:
            self.content_area.add_widget(al)

        self.tc_master_tabs = self.tc_inputs + [self.btn_issue_tc, self.btn_save_tc, self.btn_search_tc, self.btn_update_tc, self.btn_delete_tc, self.btn_print_tc, self.btn_download_tc_fmt, self.btn_upload_tc_excel]
        self.tc_tab_index = 0
        self.tc_fields['TRANSFER CERTIFICATE NUMBER'].text = self._get_next_auto_tc_number()

    def _load_tc_student_photo(self, sr_no_str, saved_path=""):
        import os
        clean_sr = str(sr_no_str).strip().replace('.0', '')
        found_p = ""
        if saved_path and os.path.exists(saved_path):
            found_p = saved_path
        elif clean_sr:
            no_zero_sr = clean_sr.lstrip('0') or '0'
            candidate_names = list(dict.fromkeys([clean_sr, no_zero_sr]))
            for folder in [PHOTO_DIR, os.getcwd()]:
                for c_name in candidate_names:
                    for ext in ['.jpg', '.jpeg', '.png', '.bmp']:
                        p_try = os.path.join(folder, f"{c_name}{ext}")
                        if os.path.exists(p_try):
                            found_p = p_try
                            break
                    if found_p:
                        break
                if found_p:
                    break

        if found_p:
            self.tc_photo_path_str = found_p
            if hasattr(self, 'tc_photo_widget'):
                self.tc_photo_widget.source = found_p
                self.tc_photo_widget.reload()
        else:
            self.tc_photo_path_str = ""
            if hasattr(self, 'tc_photo_widget'):
                logo_p = get_exe_safe_path("logo.png")
                self.tc_photo_widget.source = logo_p if os.path.exists(logo_p) else ''
                self.tc_photo_widget.reload()

    def _get_next_auto_tc_number(self):
        import os, re
        from datetime import datetime
        now = datetime.today()
        start_yr = now.year if now.month >= 4 else (now.year - 1)
        curr_sess_tag = f"{start_yr}-{str(start_yr + 1)[-2:]}"

        max_seq = 0
        tc_file = 'TC_Database.xlsx'
        if os.path.exists(tc_file):
            try:
                df_tc = pd.read_excel(tc_file, dtype=str)
                for _, r_t in df_tc.iterrows():
                    for col_n in ['TRANSFER CERTIFICATE NUMBER', 'DUPLICATE TC NUMBER']:
                        val_str = str(r_t.get(col_n, '')).strip()
                        if curr_sess_tag in val_str:
                            m = re.match(r'^(\d+)\s*/', val_str)
                            if m:
                                num_v = int(m.group(1))
                                if num_v > max_seq:
                                    max_seq = num_v
            except Exception:
                pass
        return f"{max_seq + 1:02d}/{curr_sess_tag}"

    def reset_tc_fields_action(self, instance):
        for k, v in self.tc_fields.items():
            if not isinstance(v, Spinner):
                v.text = ''
        if 'SCHOOL NAME' in self.tc_fields: self.tc_fields['SCHOOL NAME'].text = 'PRIMARY SCHOOL PANAUTA'
        if 'PLACE' in self.tc_fields: self.tc_fields['PLACE'].text = 'PANAUTA'
        if 'TRANSFER CERTIFICATE NUMBER' in self.tc_fields:
            self.tc_fields['TRANSFER CERTIFICATE NUMBER'].text = self._get_next_auto_tc_number()
        self._load_tc_student_photo("")
    def issue_tc_master_action(self, instance):
        from datetime import datetime
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.textinput import TextInput
        from kivy.uix.button import Button
        from kivy.uix.label import Label
        from kivy.uix.popup import Popup

        is_mob = (kivy_platform != 'win')
        st_name = self.tc_fields["STUDENT'S NAME"].text.strip()
        sr_no_tc = self.tc_fields['ADMISSION NUMBER (SR NO)'].text.strip().replace('.0', '')
        tc_num = self.tc_fields['TRANSFER CERTIFICATE NUMBER'].text.strip()

        if not st_name or not sr_no_tc:
            self.popup('System Alert', "Please enter or search Student SR No. and Name first!")
            return

        tc_file = 'TC_Database.xlsx'
        today_str = datetime.today().strftime('%d-%m-%Y')

        already_issued = False
        prev_tc_no = ""
        prev_issue_date = ""

        if os.path.exists(tc_file):
            try:
                df_tc = pd.read_excel(tc_file, dtype=str)
                for _, r_t in df_tc.iterrows():
                    r_sr = str(r_t.get('ADMISSION NUMBER (SR NO)', '')).strip().replace('.0', '')
                    r_tc = str(r_t.get('TRANSFER CERTIFICATE NUMBER', '')).strip()
                    r_dt = str(r_t.get('TC ISSUE DATE', r_t.get('SCHOOL LEAVING DATE', ''))).strip()
                    if r_sr == sr_no_tc and r_tc and r_tc.lower() not in ['nan', 'none']:
                        already_issued = True
                        prev_tc_no = r_tc
                        prev_issue_date = r_dt if r_dt and r_dt.lower() not in ['nan', 'none'] else 'Recorded'
                        break
            except Exception:
                pass

        def _commit_tc_and_student_db(final_tc_no, final_issue_date, is_dup=False, dup_tc_no="", dup_date=""):
            if not self.tc_fields['SCHOOL LEAVING DATE'].text.strip():
                self.tc_fields['SCHOOL LEAVING DATE'].text = final_issue_date
            if not is_dup:
                self.tc_fields['TRANSFER CERTIFICATE NUMBER'].text = final_tc_no

            row_data = {k: v.text.strip() for k, v in self.tc_fields.items()}
            row_data['TC ISSUE DATE'] = final_issue_date
            row_data['PHOTO PATH'] = getattr(self, 'tc_photo_path_str', '')
            if is_dup:
                row_data['DUPLICATE TC NUMBER'] = dup_tc_no
                row_data['DUPLICATE TC ISSUE DATE'] = dup_date
                row_data['TC COPY TYPE'] = 'DUPLICATE COPY'
            else:
                row_data['TC COPY TYPE'] = 'ORIGINAL COPY'

            all_tc_cols = list(row_data.keys())
            if not os.path.exists(tc_file):
                pd.DataFrame([row_data], columns=all_tc_cols).to_excel(tc_file, index=False)
            else:
                old_tc = pd.read_excel(tc_file, dtype=str)
                for col_e in old_tc.columns:
                    if col_e not in all_tc_cols:
                        all_tc_cols.append(col_e)
                kept_tc = []
                for _, r_old in old_tc.iterrows():
                    old_sr = str(r_old.get('ADMISSION NUMBER (SR NO)', '')).strip().replace('.0', '')
                    if old_sr == sr_no_tc:
                        continue
                    kept_tc.append({c: ('' if str(r_old.get(c, '')).lower() in ['nan', 'none'] else str(r_old.get(c, '')).strip()) for c in all_tc_cols})
                kept_tc.append({c: row_data.get(c, '') for c in all_tc_cols})
                pd.DataFrame(kept_tc, columns=all_tc_cols).to_excel(tc_file, index=False)

            if os.path.exists(EXCEL_FILE):
                st_df = pd.read_excel(EXCEL_FILE, dtype=str)
                tc_sess_yr = get_academic_session_start_year(final_issue_date)
                tc_sess_col = f"SESSION_{tc_sess_yr}_{tc_sess_yr+1}"

                all_st_cols = list(st_df.columns)
                extra_cols = ['STUDENT STATUS', 'TC NUMBER', 'TC ISSUE DATE', 'TERMINATION DATE', 'TC REASON', tc_sess_col]
                if is_dup:
                    extra_cols.extend(['DUPLICATE TC NUMBER', 'DUPLICATE TC ISSUE DATE'])
                for ec in extra_cols:
                    if ec not in all_st_cols:
                        all_st_cols.append(ec)

                status_msg = f"Left School with TC ({tc_sess_yr}-{tc_sess_yr+1})"
                updated_st_rows = []
                for _, r_st in st_df.iterrows():
                    rd = {c: ('' if str(r_st.get(c, '')).lower() in ['nan', 'none'] else str(r_st.get(c, '')).strip()) for c in all_st_cols}
                    if rd.get('SR NO', '').replace('.0', '').strip() == sr_no_tc:
                        rd['STUDENT STATUS'] = status_msg
                        rd['CLASS'] = status_msg
                        rd['TC NUMBER'] = final_tc_no
                        rd['TC ISSUE DATE'] = final_issue_date
                        rd['TERMINATION DATE'] = final_issue_date
                        rd['TC REASON'] = self.tc_fields['SCHOOL LEAVING REASON'].text.strip()
                        rd[tc_sess_col] = status_msg
                        if is_dup:
                            rd['DUPLICATE TC NUMBER'] = dup_tc_no
                            rd['DUPLICATE TC ISSUE DATE'] = dup_date
                    updated_st_rows.append(rd)

                pd.DataFrame(updated_st_rows, columns=all_st_cols).to_excel(EXCEL_FILE, index=False)

            if hasattr(self, '_excel_ram_cache'):
                self._excel_ram_cache = {}

        if already_issued:
            pl_dup = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 18, spacing=dp(10))
            lbl_warn = Label(
                text=f"ALREADY T.C. ISSUED!\n\nOriginal T.C. Number: {prev_tc_no}\nT.C. Issued Date: {prev_issue_date}\n\nDo you want to issue Duplicate Copy?",
                color=(1, 0.9, 0.4, 1),
                bold=True,
                font_size=sp(13.5) if is_mob else 13.5,
                halign='center',
                valign='middle',
                size_hint_y=None,
                height=dp(115) if is_mob else 105
            )
            lbl_warn.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(8), None)))
            pl_dup.add_widget(lbl_warn)

            btn_row = BoxLayout(spacing=dp(12), size_hint_y=None, height=dp(44) if is_mob else 38)
            btn_yes = Button(text='YES (ISSUE DUPLICATE)', background_color=(0.05, 0.55, 0.2, 1), bold=True, font_size=sp(12.5) if is_mob else 12.5)
            btn_no = Button(text='NO / CANCEL', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12.5) if is_mob else 12.5)
            btn_row.add_widget(btn_yes)
            btn_row.add_widget(btn_no)
            pl_dup.add_widget(btn_row)

            pop_confirm = Popup(
                title='Duplicate T.C. Confirmation',
                content=pl_dup,
                size_hint=(0.94, 0.48) if is_mob else (0.50, 0.42),
                auto_dismiss=False,
                background='',
                background_color=(0.14, 0.14, 0.14, 0.98)
            )
            btn_no.bind(on_press=pop_confirm.dismiss)

            def _open_duplicate_entry_popup(x):
                pop_confirm.dismiss()
                pl_in = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 18, spacing=dp(10))
                pl_in.add_widget(Label(text='Duplicate T.C. Number (Auto Next):', color=(1, 1, 1, 1), bold=True, font_size=sp(13) if is_mob else 13, size_hint_y=None, height=dp(24)))
                next_dup_auto = self._get_next_auto_tc_number()
                in_dup_no = TextInput(text=next_dup_auto, multiline=False, halign='center', font_size=sp(15) if is_mob else 14, size_hint_y=None, height=dp(42) if is_mob else 36)
                pl_in.add_widget(in_dup_no)

                pl_in.add_widget(Label(text='Duplicate T.C. Issued Date (DD-MM-YYYY):', color=(1, 1, 1, 1), bold=True, font_size=sp(13) if is_mob else 13, size_hint_y=None, height=dp(24)))
                in_dup_dt = TextInput(text=today_str, multiline=False, halign='center', font_size=sp(15) if is_mob else 14, size_hint_y=None, height=dp(42) if is_mob else 36)
                pl_in.add_widget(in_dup_dt)

                b_act = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44) if is_mob else 38)
                b_gen = Button(text='SAVE & PRINT DUPLICATE TC', background_color=(0.05, 0.55, 0.2, 1), bold=True, font_size=sp(12) if is_mob else 12)
                b_can = Button(text='CANCEL', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12) if is_mob else 12)
                b_act.add_widget(b_gen); b_act.add_widget(b_can)
                pl_in.add_widget(b_act)

                pop_in = Popup(
                    title='Duplicate T.C. Details',
                    content=pl_in,
                    size_hint=(0.94, 0.52) if is_mob else (0.48, 0.45),
                    auto_dismiss=False,
                    background='',
                    background_color=(0.14, 0.14, 0.14, 0.98)
                )
                b_can.bind(on_press=pop_in.dismiss)

                def _save_dup_and_print(y):
                    d_no = in_dup_no.text.strip()
                    d_dt = in_dup_dt.text.strip() or today_str
                    if not d_no:
                        self.popup('Alert', 'Please enter Duplicate T.C. Number!')
                        return
                    try:
                        _commit_tc_and_student_db(prev_tc_no, prev_issue_date, is_dup=True, dup_tc_no=d_no, dup_date=d_dt)
                        pop_in.dismiss()
                        self.popup('Duplicate T.C. Issued', f"Duplicate T.C. Saved!\nDup T.C. No: {d_no}\nDate: {d_dt}")
                        self.generate_tc_pdf_report(None, is_duplicate=True, dup_tc_no=d_no, dup_date=d_dt)
                        self.tc_fields['TRANSFER CERTIFICATE NUMBER'].text = self._get_next_auto_tc_number()
                    except Exception as ex:
                        self.popup('Error', str(ex))

                b_gen.bind(on_press=_save_dup_and_print)
                pop_in.open()

            btn_yes.bind(on_press=_open_duplicate_entry_popup)
            pop_confirm.open()
            return

        if not tc_num:
            self.popup('System Alert', "Please enter Transfer Certificate Number first!")
            return

        issue_dt = self.tc_fields['SCHOOL LEAVING DATE'].text.strip() or today_str
        try:
            _commit_tc_and_student_db(tc_num, issue_dt, is_dup=False)
            self.popup('T.C. Issued Successfully', f"Original T.C. Issued!\nT.C. Number: {tc_num}\nIssued Date: {issue_dt}\nSaved in Student & T.C. Database.")
            self.generate_tc_pdf_report(None, is_duplicate=False)
            self.tc_fields['TRANSFER CERTIFICATE NUMBER'].text = self._get_next_auto_tc_number()
        except Exception as e:
            self.popup('T.C. Issue Error', str(e))

    def save_tc_data_action(self, instance):
        self.issue_tc_master_action(instance)
    def search_tc_data_action(self, instance):
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.textinput import TextInput
        from kivy.uix.button import Button
        from kivy.uix.label import Label
        from kivy.uix.popup import Popup

        is_mob = (kivy_platform != 'win')

        pl = BoxLayout(
            orientation='vertical',
            padding=(dp(15), dp(12)) if is_mob else (20, 15),
            spacing=dp(12) if is_mob else 12
        )

        lbl_head = Label(
            text="Enter TC Number, SR No, or Student Name:",
            color=(1, 1, 1, 1),
            bold=True,
            font_size=sp(14) if is_mob else 13,
            size_hint_y=None,
            height=dp(28) if is_mob else 22,
            halign='center',
            valign='middle'
        )
        lbl_head.bind(size=lbl_head.setter('text_size'))
        pl.add_widget(lbl_head)

        s_in = TextInput(
            multiline=False,
            size_hint_y=None,
            height=dp(44) if is_mob else 36,
            font_size=sp(16) if is_mob else 15,
            halign='center',
            background_color=(0.95, 0.95, 0.95, 1),
            padding=[dp(8), dp(8)] if is_mob else (6, 6, 6, 6)
        )
        pl.add_widget(s_in)

        b_box = BoxLayout(
            spacing=dp(12) if is_mob else 15,
            size_hint_y=None,
            height=dp(44) if is_mob else 36
        )
        btn_f = Button(text='FIND RECORD', background_color=(0, 0.55, 0.15, 1), bold=True, font_size=sp(13) if is_mob else 13)
        btn_c = Button(text='CANCEL', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(13) if is_mob else 13)
        b_box.add_widget(btn_f)
        b_box.add_widget(btn_c)
        pl.add_widget(b_box)

        if is_mob:
            pop = Popup(title='Search TC Record', content=pl, size_hint=(0.92, 0.36), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        else:
            pop = Popup(title='Search TC Record', content=pl, size_hint=(None, None), size=(480, 195), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        btn_c.bind(on_press=pop.dismiss)

        def find_tc_record(ins):
            q = s_in.text.strip().replace('.0', '').lower()
            if not q:
                self.popup('Alert', 'Please enter TC Number, SR No, or Name!')
                return

            tc_file = 'TC_Database.xlsx'
            if not os.path.exists(tc_file):
                self.popup('System Alert', "TC Database File (TC_Database.xlsx) does not exist yet!")
                return

            try:
                tc_records = self._get_fast_excel_records(tc_file) if hasattr(self, '_get_fast_excel_records') else []
                if not tc_records:
                    df = pd.read_excel(tc_file, dtype=str)
                    tc_records = [dict(r) for _, r in df.iterrows()]

                matched_row = None
                for r_item in tc_records:
                    tc_v = str(r_item.get('TRANSFER CERTIFICATE NUMBER', '')).strip().lower()
                    dup_v = str(r_item.get('DUPLICATE TC NUMBER', '')).strip().lower()
                    sr_v = str(r_item.get('ADMISSION NUMBER (SR NO)', '')).strip().replace('.0', '').lower()
                    nm_v = str(r_item.get("STUDENT'S NAME", '')).strip().lower()
                    if (tc_v and tc_v == q) or (dup_v and dup_v == q) or (sr_v and sr_v == q) or (q and q in nm_v):
                        matched_row = r_item
                        break

                if matched_row is not None:
                    for f in self.tc_fields_list:
                        if f in self.tc_fields:
                            val = str(matched_row.get(f, '')).strip()
                            if not val and f == 'RELIGION':
                                val = str(matched_row.get('RELION', '')).strip()
                            if val.endswith('.0'): val = val[:-2]
                            if val.lower() in ['nan', 'none']: val = ""
                            if val:
                                self.tc_fields[f].text = val
                    sr_loaded = self.tc_fields['ADMISSION NUMBER (SR NO)'].text.strip()
                    saved_p = str(matched_row.get('PHOTO PATH', '')).strip()
                    self._load_tc_student_photo(sr_loaded, saved_p)
                    pop.dismiss()
                    iss_dt = str(matched_row.get('TC ISSUE DATE', '')).strip()
                    dup_no = str(matched_row.get('DUPLICATE TC NUMBER', '')).strip()
                    status_note = f"\nStatus: T.C. ISSUED ({iss_dt})" if iss_dt and iss_dt.lower() not in ['nan', 'none'] else ""
                    if dup_no and dup_no.lower() not in ['nan', 'none']:
                        status_note += f"\nDuplicate T.C. No: {dup_no}"
                    self.popup('Search Engine', f"Transfer Certificate Record & Photo Loaded!{status_note}")
                else:
                    self.popup('Not Found', f'No matching TC Record found for "{s_in.text.strip()}"!')
            except Exception as e:
                self.popup('Search Error', f"Error reading TC database: {str(e)}")

        btn_f.bind(on_press=find_tc_record)
        pop.open()

    def update_tc_data_action(self, instance):
        tc_num = self.tc_fields['TRANSFER CERTIFICATE NUMBER'].text.strip()
        if not tc_num:
            self.popup('System Alert', "Transfer Certificate Number is required for updating records!")
            return

        tc_file = 'TC_Database.xlsx'
        if not os.path.exists(tc_file):
            self.popup('System Alert', "TC Database file not found!")
            return

        try:
            old_tc = pd.read_excel(tc_file, dtype=str)
            all_cols = list(self.tc_fields_list)
            for c_e in old_tc.columns:
                if c_e not in all_cols:
                    all_cols.append(c_e)
            if 'PHOTO PATH' not in all_cols:
                all_cols.append('PHOTO PATH')

            kept_rows = []
            found = False
            for _, r_tc in old_tc.iterrows():
                curr_tc = str(r_tc.get('TRANSFER CERTIFICATE NUMBER', '')).strip()
                if curr_tc == tc_num:
                    found = True
                    updated_row = {c: ('' if str(r_tc.get(c, '')).lower() in ['nan', 'none'] else str(r_tc.get(c, '')).strip()) for c in all_cols}
                    for k, v in self.tc_fields.items():
                        updated_row[k] = v.text.strip()
                    updated_row['PHOTO PATH'] = getattr(self, 'tc_photo_path_str', '')
                    kept_rows.append(updated_row)
                else:
                    kept_rows.append({c: ('' if str(r_tc.get(c, '')).lower() in ['nan', 'none'] else str(r_tc.get(c, '')).strip()) for c in all_cols})

            if found:
                pd.DataFrame(kept_rows, columns=all_cols).to_excel(tc_file, index=False)
                if hasattr(self, '_excel_ram_cache'):
                    self._excel_ram_cache = {}
                self.popup('Success', f"TC Number {tc_num} Updated and Synchronized Successfully!")
            else:
                self.popup('System Alert', f"TC Number {tc_num} not found in database to update!")
        except Exception as e:
            self.popup('Update Error', f"Write Permission Interruption: {str(e)}")

    def delete_tc_data_action(self, instance):
        tc_num = self.tc_fields['TRANSFER CERTIFICATE NUMBER'].text.strip()
        if not tc_num:
            self.popup('System Alert', "Enter or Search a TC Record first to trigger deletion!")
            return

        tc_file = 'TC_Database.xlsx'
        if not os.path.exists(tc_file):
            self.popup('System Alert', "TC Database file not found!")
            return

        try:
            old_tc = pd.read_excel(tc_file, dtype=str)
            kept_rows = []
            found = False
            for _, r_tc in old_tc.iterrows():
                curr_tc = str(r_tc.get('TRANSFER CERTIFICATE NUMBER', '')).strip()
                if curr_tc == tc_num:
                    found = True
                    continue
                kept_rows.append(dict(r_tc))

            if found:
                pd.DataFrame(kept_rows, columns=old_tc.columns).to_excel(tc_file, index=False)
                if hasattr(self, '_excel_ram_cache'):
                    self._excel_ram_cache = {}
                self.reset_tc_fields_action(None)
                self.popup('Success', f"TC Number {tc_num} Deleted permanently from database records!")
            else:
                self.popup('System Alert', f"TC Number {tc_num} not found in database records!")
        except Exception as e:
            self.popup('Deletion Error', f"Excel Matrix Conflict: {str(e)}")
       
    def generate_tc_pdf_report(self, instance, is_duplicate=False, dup_tc_no="", dup_date=""):
        import os
        from datetime import datetime
        st_name = self.tc_fields["STUDENT'S NAME"].text.strip()
        if not st_name:
            self.popup('System Alert', "Student's Name is blank! Kindly fetch or enter data first.")
            return

        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.units import mm
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
            from reportlab.lib.styles import ParagraphStyle
            from reportlab.lib import colors

            sr_clean = self.tc_fields['ADMISSION NUMBER (SR NO)'].text.strip().replace('.0', '')
            prefix = "DUP_TC" if is_duplicate else "TC_Official"
            pdf_filename = f"{prefix}_{sr_clean}_{st_name.replace(' ', '_')}.pdf"

            doc = SimpleDocTemplate(pdf_filename, pagesize=A4, rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=15)
            story = []

            HEADER_MAROON = colors.HexColor("#8B0000")
            OFFICIAL_BLUE = colors.HexColor("#0F4C81")
            STRIP_GREY = colors.HexColor("#A6A6A6")
            GRID_LINE = colors.HexColor("#595959")

            board_style = ParagraphStyle('BoardHead', fontName='Helvetica-Bold', fontSize=15, leading=18, textColor=HEADER_MAROON, alignment=1)
            sch_style = ParagraphStyle('SchHead', fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=OFFICIAL_BLUE, alignment=1)
            sub_style = ParagraphStyle('SubHead', fontName='Helvetica-Bold', fontSize=10, leading=12, textColor=colors.black, alignment=1)
            strip_style = ParagraphStyle('StripTxt', fontName='Helvetica-Bold', fontSize=11, leading=12, textColor=colors.white, alignment=1)

            cell_bold = ParagraphStyle('CellB', fontName='Helvetica-Bold', fontSize=9, leading=11, textColor=colors.black)
            cell_norm = ParagraphStyle('CellN', fontName='Helvetica', fontSize=9, leading=11, textColor=colors.black)

            story.append(Spacer(1, 5))
            story.append(Paragraph("<b>UTTAR PRADESH BASIC SHIKSHA PARISHAD, PRAYAGRAJ</b>", board_style))
            story.append(Spacer(1, 2))
            story.append(Paragraph(f"<b>{self.tc_fields['SCHOOL NAME'].text.strip()}</b>", sch_style))
            story.append(Paragraph(f"BLOCK - WAZIRGANJ, DISTRICT - {self.tc_fields['DISTRICT'].text.strip().upper()}", sub_style))
            story.append(Spacer(1, 4))
            story.append(Paragraph("<b>TRANSFER CERTIFICATE (स्थानांतरण प्रमाण पत्र)</b>", ParagraphStyle('TcTitle', fontName=MY_PROJECT_FONT, fontSize=12, leading=14, textColor=OFFICIAL_BLUE, alignment=1)))

            if is_duplicate:
                story.append(Spacer(1, 3))
                story.append(Paragraph(f"<font color='red'><b>[ DUPLICATE COPY / द्वितीय प्रति ]  •  DUP. T.C. NO: {dup_tc_no}  |  ISSUE DATE: {dup_date}</b></font>", ParagraphStyle('DupTitle', fontName=MY_PROJECT_FONT, fontSize=10.5, leading=13, alignment=1)))

            story.append(Spacer(1, 4))
            story.append(Paragraph("<b>SESSION - 2026-2027</b>", sub_style))
            story.append(Spacer(1, 6))

            s1_data = [[Paragraph("<b>FOR OFFICE USE ONLY</b>", strip_style)]]
            t_s1 = Table(s1_data, colWidths=[565], rowHeights=[20])
            t_s1.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), STRIP_GREY), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
            story.append(t_s1)

            tc_no_disp = f"{self.tc_fields['TRANSFER CERTIFICATE NUMBER'].text.strip()} (Dup: {dup_tc_no})" if is_duplicate else self.tc_fields['TRANSFER CERTIFICATE NUMBER'].text.strip()
            office_grid = [
                [Paragraph("<b>TRANSFER CERTIFICATE NO.</b>", cell_bold), Paragraph(tc_no_disp, cell_bold),
                 Paragraph("<b>PEN NUMBER</b>", cell_bold), Paragraph(self.tc_fields['PEN NO'].text.strip(), cell_norm)],
                [Paragraph("<b>APAAR ID</b>", cell_bold), Paragraph(self.tc_fields["APAAR ID"].text.strip(), cell_norm),
                 Paragraph("<b>SR NUMBER (ADMISSION NO.)</b>", cell_bold), Paragraph(sr_clean, cell_norm)]
            ]
            t_office = Table(office_grid, colWidths=[125, 157, 140, 143], rowHeights=[22, 22])
            t_office.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 1, GRID_LINE),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#F2F2F2")),
                ('BACKGROUND', (2, 0), (2, -1), colors.HexColor("#F2F2F2")),
                ('LEFTPADDING', (0, 0), (-1, -1), 6)
            ]))
            story.append(t_office)
            story.append(Spacer(1, 4))

            s2_data = [[Paragraph("<b>STUDENT DETAIL</b>", strip_style)]]
            t_s2 = Table(s2_data, colWidths=[565], rowHeights=[20])
            t_s2.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), STRIP_GREY), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
            story.append(t_s2)

            p_path = getattr(self, 'tc_photo_path_str', '')
            if not (p_path and os.path.exists(p_path)) and sr_clean:
                no_z_sr = sr_clean.lstrip('0') or '0'
                for c_nm in list(dict.fromkeys([sr_clean, no_z_sr])):
                    for ext in ['.jpg', '.jpeg', '.png', '.bmp']:
                        p_try = os.path.join(PHOTO_DIR, f"{c_nm}{ext}")
                        if os.path.exists(p_try):
                            p_path = p_try
                            break
                    if p_path:
                        break

            if p_path and os.path.exists(p_path):
                try:
                    photo_flow = Image(p_path, width=30*mm, height=38*mm)
                except Exception:
                    photo_flow = Paragraph("<b>STUDENT<br/>PHOTO</b>", ParagraphStyle('PhB', fontName='Helvetica-Bold', fontSize=8, alignment=1))
            else:
                photo_flow = Paragraph("<b>AFFIX<br/>STUDENT<br/>PHOTO</b>", ParagraphStyle('PhB', fontName='Helvetica-Bold', fontSize=8, alignment=1))

            photo_box_tbl = Table([[photo_flow], [Paragraph("<b>STUDENT PHOTO</b>", ParagraphStyle('PhCap', fontName='Helvetica-Bold', fontSize=7, alignment=1))]], colWidths=[102], rowHeights=[115, 16])
            photo_box_tbl.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 1, OFFICIAL_BLUE),
                ('BACKGROUND', (0, 1), (0, 1), colors.HexColor("#EBF3FA")),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER')
            ]))

            student_grid = [
                [Paragraph("<b>STUDENT'S FULL NAME</b>", cell_bold), Paragraph(st_name.upper(), cell_bold), photo_box_tbl],
                [Paragraph("<b>FATHER'S NAME / GUARDIAN</b>", cell_bold), Paragraph(self.tc_fields["FATHER'S NAME"].text.strip().upper(), cell_norm), ""],
                [Paragraph("<b>MOTHER'S NAME</b>", cell_bold), Paragraph(self.tc_fields["MOTHER'S NAME"].text.strip().upper(), cell_norm), ""],
                [Paragraph("<b>DATE OF BIRTH (IN NUMBERS)</b>", cell_bold), Paragraph(self.tc_fields["DATE OF BIRTH (IN NUMBERS)"].text.strip(), cell_bold), ""],
                [Paragraph("<b>DATE OF BIRTH (IN WORDS)</b>", cell_bold), Paragraph(self.tc_fields["DATE OF BIRTH (IN WORDS)"].text.strip().upper(), cell_norm), ""],
                [Paragraph("<b>CATEGORY / CASTE</b>", cell_bold), Paragraph(self.tc_fields["CASTE"].text.strip(), cell_norm), ""],
                [Paragraph("<b>RELIGION</b>", cell_bold), Paragraph(self.tc_fields["RELIGION"].text.strip(), cell_norm), ""],
                [Paragraph("<b>AADHAR NUMBER (STUDENT)</b>", cell_bold), Paragraph(self.tc_fields["AADHAR NUMBER"].text.strip(), cell_norm), ""],
                [Paragraph("<b>PERMANENT ADDRESS</b>", cell_bold), Paragraph(self.tc_fields["ADDRESS"].text.strip(), cell_norm), ""],
                [Paragraph("<b>PLACE OF BIRTH</b>", cell_bold), Paragraph(self.tc_fields["PLACE"].text.strip(), cell_norm), ""],
                [Paragraph("<b>TEHSIL</b>", cell_bold), Paragraph(self.tc_fields["TEHSIL"].text.strip(), cell_norm), ""],
                [Paragraph("<b>ADMISSION DATE</b>", cell_bold), Paragraph(self.tc_fields['ADMISSION DATE'].text.strip(), cell_norm), ""],
                [Paragraph("<b>DURATION OF RESIDENCE IN UP</b>", cell_bold), Paragraph(self.tc_fields["DURATION OF RESIDENCE IN UP"].text.strip(), cell_norm), ""]
            ]
            t_student = Table(student_grid, colWidths=[185, 270, 110], rowHeights=[21]*13)
            t_student.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 1, GRID_LINE),
                ('SPAN', (2, 0), (2, 6)),
                ('SPAN', (2, 7), (2, 12)),
                ('VALIGN', (0, 0), (1, -1), 'MIDDLE'),
                ('VALIGN', (2, 0), (2, 6), 'MIDDLE'),
                ('ALIGN', (2, 0), (2, 6), 'CENTER'),
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#F9F9F9")),
                ('LEFTPADDING', (0, 0), (1, -1), 8)
            ]))
            story.append(t_student)
            story.append(Spacer(1, 4))

            s3_data = [[Paragraph("<b>ACADEMIC DETAIL</b>", strip_style)]]
            t_s3 = Table(s3_data, colWidths=[565], rowHeights=[20])
            t_s3.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), STRIP_GREY), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
            story.append(t_s3)

            bank_grid = [
                [Paragraph("<b>HIGHEST CLASS EXAM PASSED</b>", cell_bold), Paragraph(self.tc_fields["HIGHEST EXAM PASSED"].text.strip(), cell_norm),
                 Paragraph("<b>EXAM PASSED DATE</b>", cell_bold), Paragraph(self.tc_fields["EXAM PASSED DATE"].text.strip(), cell_norm)],
                [Paragraph("<b>LAST DATE OF SCHOOL</b>", cell_bold), Paragraph(self.tc_fields["LAST DATE OF SCHOOL"].text.strip(), cell_norm),
                 Paragraph("<b>SCHOOL LEAVING DATE</b>", cell_bold), Paragraph(self.tc_fields["SCHOOL LEAVING DATE"].text.strip(), cell_norm)],
                [Paragraph("<b>SCHOOL LEAVING REASON</b>", cell_bold), Paragraph(self.tc_fields["SCHOOL LEAVING REASON"].text.strip(), cell_norm),
                 Paragraph("<b>LANGUAGE MEDIUM</b>", cell_bold), Paragraph(self.tc_fields["LANGUAGE"].text.strip(), cell_norm)],
                [Paragraph("<b>STUDENT CHARACTER</b>", cell_bold), Paragraph(self.tc_fields["CHARACTER STATUS"].text.strip(), cell_norm),
                 Paragraph("<b>GUARDIAN OCCUPATION</b>", cell_bold), Paragraph(self.tc_fields["OCCUPATION"].text.strip(), cell_norm)]
            ]
            t_bank = Table(bank_grid, colWidths=[180, 115, 150, 120], rowHeights=[21]*4)
            t_bank.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 1, GRID_LINE),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#F9F9F9")),
                ('BACKGROUND', (2, 0), (2, -1), colors.HexColor("#F9F9F9")),
                ('LEFTPADDING', (0, 0), (-1, -1), 6)
            ]))
            story.append(t_bank)
            story.append(Spacer(1, 95))

            current_date_text = dup_date if (is_duplicate and dup_date) else (self.tc_fields['SCHOOL LEAVING DATE'].text.strip() or datetime.today().strftime('%d-%m-%Y'))
            sig_data = [
                [Paragraph(f"<b>DATE -</b> {current_date_text}", cell_bold),
                 Paragraph("<b>PRINCIPAL'S SIGNATURE</b><br/>(With Official School Stamp)", ParagraphStyle('H_Sig', fontName='Helvetica-Bold', fontSize=10, alignment=2))]
            ]
            t_sig = Table(sig_data, colWidths=[250, 315], rowHeights=40)
            t_sig.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'BOTTOM'),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ('ALIGN', (0, 0), (0, 0), 'LEFT'),
                ('ALIGN', (1, 0), (1, 0), 'RIGHT')
            ]))
            story.append(t_sig)

            def draw_page_border_frame(canvas, document):
                canvas.saveState()
                canvas.setStrokeColor(HEADER_MAROON)
                canvas.setLineWidth(2)
                canvas.rect(8, 8, 579, 826)
                canvas.setStrokeColor(OFFICIAL_BLUE)
                canvas.setLineWidth(0.8)
                canvas.rect(11, 11, 573, 820)

                if os.path.exists(get_exe_safe_path("logo.png")):
                    try:
                        canvas.drawImage(get_exe_safe_path("logo.png"), 510, 750, width=55, height=55, mask='auto')
                    except Exception:
                        pass
                    try:
                        canvas.setFillAlpha(0.08)
                        canvas.drawImage(get_exe_safe_path("logo.png"), 172, 296, width=250, height=250, mask='auto')
                    except Exception:
                        pass
                canvas.restoreState()

            doc.build(story, onFirstPage=draw_page_border_frame)
            self.popup('Print Engine', f"UP Government Format T.C. PDF Generated!\nSaved as: {pdf_filename}")
            open_file_cross_platform(pdf_filename)

        except Exception as e:
            self.popup('Print Error', f"ReportLab Compiler Interruption: {str(e)}")

    def action_download_tc_excel_format(self, instance):
        import openpyxl
        TEMPLATE_FILE = 'TC_Upload_Template.xlsx'
        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.append(self.tc_fields_list)
            wb.save(TEMPLATE_FILE)
            self.popup('Template Downloaded', f"✅ TC Upload Template Generated!\nFile: {TEMPLATE_FILE}")
            open_file_cross_platform(TEMPLATE_FILE)
        except Exception as e:
            self.popup('Export Failed', str(e))

    def action_download_tc_format(self, instance):
        self.action_download_tc_excel_format(instance)

    def action_upload_tc_excel_database(self, instance):
        def process_tc_excel_file(file_path):
            if not file_path:
                return
            try:
                df_up = pd.read_csv(file_path, dtype=str) if file_path.lower().endswith('.csv') else pd.read_excel(file_path, dtype=str)
                df_up.columns = [str(c).strip().upper() for c in df_up.columns]
                tc_file = 'TC_Database.xlsx'
                new_rows = []
                for _, r_raw in df_up.iterrows():
                    r_map = {str(k).strip().upper(): ('' if str(v).strip().lower() in ['nan', 'none'] else str(v).strip()) for k, v in dict(r_raw).items()}
                    row_out = {col: r_map.get(col, '') for col in self.tc_fields_list}
                    if not row_out['RELIGION'] and r_map.get('RELION'):
                        row_out['RELIGION'] = r_map['RELION']
                    if not row_out['ADMISSION NUMBER (SR NO)'] and r_map.get('SR NO'):
                        row_out['ADMISSION NUMBER (SR NO)'] = r_map['SR NO']
                    if not row_out["STUDENT'S NAME"] and r_map.get('NAME'):
                        row_out["STUDENT'S NAME"] = r_map['NAME']
                    if row_out['TRANSFER CERTIFICATE NUMBER'] or row_out['ADMISSION NUMBER (SR NO)']:
                        new_rows.append(row_out)

                if not new_rows:
                    self.popup('Alert', 'Excel me koi valid TC record nahi mila!')
                    return

                df_new = pd.DataFrame(new_rows, columns=self.tc_fields_list)
                if not os.path.exists(tc_file):
                    df_new.to_excel(tc_file, index=False)
                else:
                    pd.concat([pd.read_excel(tc_file, dtype=str), df_new], ignore_index=True).to_excel(tc_file, index=False)

                if hasattr(self, '_excel_ram_cache'):
                    self._excel_ram_cache = {}
                self.popup('Success', f"{len(new_rows)} TC Records Uploaded Successfully!")
            except Exception as ex:
                self.popup('Upload Error', str(ex))

        select_file_cross_platform("Select TC Excel File", [("Excel & CSV Files", "*.xlsx *.xls *.csv")], process_tc_excel_file)

    def generate_admission_form_pdf(self, instance):
        import os
        PHOTO_DIR = 'student_photos'
        
        # 1. Flexible Student Name Fetcher Lock
        st_name = ""
        name_keys = ["NAME", "STUDENT NAME", "NAME OF STUDENT", "STUDENT'S NAME"]
        for nk in name_keys:
            if nk in self.fields and self.fields[nk].text.strip():
                st_name = self.fields[nk].text.strip(); break
        if not st_name:
            for k, v in self.fields.items():
                if "name" in k.lower() and "father" not in k.lower() and "mother" not in k.lower():
                    st_name = v.text.strip(); break
                    
        if not st_name or st_name.lower() == "student":
            self.popup('System Alert', "Student's Name is blank! Kindly enter or search details first."); return
            
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
            from reportlab.lib.units import mm
            
            pdf_filename = f"Admission_Form_{st_name.replace(' ', '_')}.pdf"
            doc = SimpleDocTemplate(pdf_filename, pagesize=A4, rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=15)
            story = []
            
            HEADER_MAROON = colors.HexColor("#8B0000") 
            OFFICIAL_BLUE = colors.HexColor("#0F4C81") 
            STRIP_GREY = colors.HexColor("#A6A6A6")    
            GRID_LINE = colors.HexColor("#595959")     
            
            styles = getSampleStyleSheet()
            board_style = ParagraphStyle('B_Head', fontName='Helvetica-Bold', fontSize=13, leading=16, textColor=HEADER_MAROON, alignment=1)
            sch_style = ParagraphStyle('S_Head', fontName='Helvetica-Bold', fontSize=17, leading=20, textColor=OFFICIAL_BLUE, alignment=1)
            sub_style = ParagraphStyle('Sub_Head', fontName='Helvetica-Bold', fontSize=9, leading=11, textColor=colors.black, alignment=1)
            strip_style = ParagraphStyle('Str_Txt', fontName='Helvetica-Bold', fontSize=11, leading=13, textColor=colors.white, alignment=1)
            
            cell_bold = ParagraphStyle('C_B', fontName='Helvetica-Bold', fontSize=9, leading=11, textColor=colors.black)
            cell_norm = ParagraphStyle('C_N', fontName='Helvetica', fontSize=9, leading=11, textColor=colors.black)
            
            # --- ✨ 2. SMART LOGO HEADER GRID MATRIX ENGINE ---
            # Top Left: basic.png (48x48 mm/points)
            if os.path.exists(get_exe_safe_path("basic.png")):
                left_logo = Image(get_exe_safe_path("basic.png"), width=48, height=48)
            else:
                left_logo = Paragraph("", sub_style)
                
            # --- ✨ 2. SMART LOGO HEADER GRID MATRIX ENGINE ---
            # Top Left: basic.png (बिना कटे परफेक्ट फिट करने के लिए 45x45 साइज)
            if os.path.exists(get_exe_safe_path("basic.png")):
                left_logo = Image(get_exe_safe_path("basic.png"), width=45, height=45)
            else:
                left_logo = Paragraph("", sub_style)
                
            # Top Right: School Logo 
            if os.path.exists(get_exe_safe_path("logo.png")):
                right_logo = Image(get_exe_safe_path("logo.png"), width=45, height=45)
            else:
                right_logo = Paragraph("", sub_style)
                
            # Center Text Layout
            center_text_block = [
                Paragraph("<b>UTTAR PRADESH BASIC SHIKSHA PARISHAD, PRAYAGRAJ</b>", board_style),
                Spacer(1, 1),
                Paragraph("<b>PRIMARY SCHOOL PANAUTA</b>", sch_style),
                Paragraph("BLOCK - WAZIRGANJ, DISTRICT - BUDAUN, 243601", sub_style),
                Spacer(1, 2),
                Paragraph("<b>STUDENT PROFILE </b>", ParagraphStyle('FormT', fontName='Helvetica-Bold', fontSize=12, leading=14, textColor=OFFICIAL_BLUE, alignment=1)),
                Spacer(1, 1),
                Paragraph("<b>SESSION - 2026-2027</b>", sub_style)
            ]
            
            # ✨ फिक्स चौड़ाई: बाईं तरफ 60, बीच में 445 और दाईं तरफ 60 पॉइंट का स्पेस अलॉट कर दिया गया है
            header_table_data = [[left_logo, center_text_block, right_logo]]
            t_master_header = Table(header_table_data, colWidths=[60, 445, 60])
            t_master_header.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('ALIGN', (0,0), (0,0), 'LEFT'),
                ('ALIGN', (2,0), (2,0), 'RIGHT'),
                ('LEFTPADDING', (0,0), (-1,-1), 0),
                ('RIGHTPADDING', (0,0), (-1,-1), 0),
                ('TOPPADDING', (0,0), (-1,-1), 0),
                ('BOTTOMPADDING', (0,0), (-1,-1), 0)
            ]))
            story.append(t_master_header)
            story.append(Spacer(1, 6))
            
            # --- SECTION 1: OFFICE USE STRIP ---
            s1_data = [[Paragraph("<b>FOR OFFICE USE ONLY</b>", strip_style)]]
            t_s1 = Table(s1_data, colWidths=565, rowHeights=18)
            t_s1.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), STRIP_GREY), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
            story.append(t_s1)
            
            def f_txt(keywords_list, default=""):
                for kw in keywords_list:
                    if kw in self.fields: return self.fields[kw].text.strip()
                    for screen_key, widget in self.fields.items():
                        clean_sk = screen_key.lower().replace("'", "").replace("’", "").strip()
                        clean_kw = kw.lower().replace("'", "").replace("’", "").strip()
                        if clean_kw in clean_sk:
                            return widget.text.strip()
                return default
            
            # 👑 [क्लीन डेट्स फॉर्मेटर एवं PRESENT CLASS लॉक - Windows + Android क्रॉस-प्लेटफ़ॉर्म]
            adm_date = format_date_dd_mm_yyyy(f_txt(['ADMISSION DATE', 'DATE OF ADMISSION', 'DOA']))
            dob_num = format_date_dd_mm_yyyy(f_txt(['DATE OF BIRTH (DDMMYYYY)', 'DATE OF BIRTH', 'DOB']))
            
            sr_for_check = f_txt(['SR NO', 'SR NUMBER', 'ADMISSION NO']).replace('.0', '')
            selected_cls_on_screen = f_txt(['CLASS'])
            
            present_class_val = selected_cls_on_screen
            if sr_for_check and os.path.exists(EXCEL_FILE):
                try:
                    df_chk = pd.read_excel(EXCEL_FILE, dtype=str)
                    if 'CLASS' in df_chk.columns and 'SR NO' in df_chk.columns:
                        for _, r_chk in df_chk.iterrows():
                            if str(r_chk.get('SR NO', '')).strip().replace('.0', '') == sr_for_check:
                                db_cls = str(r_chk.get('CLASS', '')).strip()
                                if db_cls and db_cls.lower() != 'nan':
                                    present_class_val = db_cls
                except Exception:
                    pass
            else:
                present_class_val, _ = calculate_promoted_class_history(adm_date, selected_cls_on_screen)
            
            office_grid = [
                [Paragraph("<b>PEN NUMBER</b>", cell_bold), Paragraph(f_txt(['PEN NO', 'PEN NUMBER']), cell_norm),
                 Paragraph("<b>SR NUMBER</b>", cell_bold), Paragraph(sr_for_check, cell_bold)],
                [Paragraph("<b>ADMISSION DATE</b>", cell_bold), Paragraph(adm_date, cell_norm),
                 Paragraph("<b>PRESENT CLASS</b>", cell_bold), Paragraph(present_class_val, cell_bold)]
            ]
            t_office = Table(office_grid, colWidths=[120, 162, 143, 140], rowHeights=[20]*2)
            t_office.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 1, GRID_LINE), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('BACKGROUND', (0,0), (0,-1), colors.HexColor("#F2F2F2")), ('BACKGROUND', (2,0), (2,-1), colors.HexColor("#F2F2F2")),
                ('LEFTPADDING', (0,0), (-1,-1), 6)
            ]))
            story.append(t_office)
            story.append(Spacer(1, 4))
            
            # --- SECTION 2: STUDENT DETAIL STRIP ---
            s2_data = [[Paragraph("<b>STUDENT DETAIL</b>", strip_style)]]
            t_s2 = Table(s2_data, colWidths=565, rowHeights=18)
            t_s2.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), STRIP_GREY), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
            story.append(t_s2)
            
            student_left_fields = [
                [Paragraph("<b>NAME OF STUDENT</b>", cell_bold), Paragraph(st_name.upper(), cell_bold)],
                [Paragraph("<b>FATHER'S NAME</b>", cell_bold), Paragraph(f_txt(["FATHER'S NAME", "FATHER NAME", "FATHERS NAME"]).upper(), cell_norm)],
                [Paragraph("<b>MOTHER'S NAME</b>", cell_bold), Paragraph(f_txt(["MOTHER'S NAME", "MOTHER NAME", "MOTHERS NAME"]).upper(), cell_norm)],
                [Paragraph("<b>FATHER/MOTHER's NAME AS PER STUDENT'S AADHAR</b>", cell_bold), Paragraph(f_txt(["FATHER'S NAME AS PER STUDENT'S Aadhaar", "FATHER'S NAME AS PER STUDENT'S AADHAAR", "AADHAR NAME"]).upper(), cell_norm)],
                [Paragraph("<b>DATE OF BIRTH (IN NUMBERS)</b>", cell_bold), Paragraph(dob_num, cell_bold)],
                [Paragraph("<b>DATE OF BIRTH (IN WORDS)</b>", cell_bold), Paragraph(f_txt(['DATE OF BIRTH (IN WORDS)', 'WORDS', 'IN WORD']).upper(), cell_norm)],
                [Paragraph("<b>ADDRESS</b>", cell_bold), Paragraph(f_txt(['ADDRESS']).upper(), cell_norm)],
                [Paragraph("<b>GENDER</b>", cell_bold), Paragraph(f_txt(['GENDER']), cell_norm)],
                [Paragraph("<b>MOBILE NUMBER</b>", cell_bold), Paragraph(f_txt(['MOBILE NUMBER', 'MOBILE NO']), cell_norm)],
                [Paragraph("<b>CATEGORY / CASTE</b>", cell_bold), Paragraph(f_txt(['CATEGORY', 'CASTE']), cell_norm)],
                [Paragraph("<b>STUDENT'S AADHAR NUMBER</b>", cell_bold), Paragraph(f_txt(["ST Aadhaar NO", "STUDENT'S AADHAR NUMBER", "ST AADHAR"]), cell_norm)],
                [Paragraph("<b>FATHER'S AADHAR NUMBER</b>", cell_bold), Paragraph(f_txt(['FATHER Aadhaar NO', 'FATHER AADHAR']), cell_norm)],
                [Paragraph("<b>MOTHER'S AADHAR NUMBER</b>", cell_bold), Paragraph(f_txt(['MOTHER Aadhaar NO', 'MOTHER AADHAR']), cell_norm)]
            ]
            
            t_st_left = Table(student_left_fields, colWidths=[180, 250], rowHeights=[20]*13)
            t_st_left.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 1, GRID_LINE), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('BACKGROUND', (0,0), (0,-1), colors.HexColor("#F9F9F9")), ('LEFTPADDING', (0,0), (-1,-1), 6)
            ]))
            
            st_block = [[t_st_left, Spacer(1, 1)]]
            t_st_main = Table(st_block, colWidths=[430, 135])
            t_st_main.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'TOP'), 
                ('LEFTPADDING', (0,0), (-1,-1), 0), 
                ('RIGHTPADDING', (0,0), (-1,-1), 0),
                ('TOPPADDING', (0,0), (-1,-1), 0),
                ('BOTTOMPADDING', (0,0), (-1,-1), 0)
            ]))
            story.append(t_st_main)
            story.append(Spacer(1, 4))
            
            # --- SECTION 3: BANK DETAIL STRIP ---
            s3_data = [[Paragraph("<b>BANK DETAIL</b>", strip_style)]]
            t_s3 = Table(s3_data, colWidths=565, rowHeights=18)
            t_s3.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), STRIP_GREY), 
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), 
                ('ALIGN', (0,0), (-1,-1), 'CENTER')
            ]))
            story.append(t_s3)
            story.append(Spacer(1, 4))
            
            bank_grid = [
                [Paragraph("<b>BANK NAME</b>", cell_bold), Paragraph(f_txt(['BANK NAME', 'BANK']), cell_norm),
                 Paragraph("<b>BANK IFSC CODE</b>", cell_bold), Paragraph(f_txt(['BANK IFSC CODE', 'IFSC']), cell_norm)],
                [Paragraph("<b>BANK ACCOUNT NUMBER</b>", cell_bold), Paragraph(f_txt(['A/C NUMBER', 'ACCOUNT NUMBER']), cell_norm),
                 Paragraph("<b>ACCOUNT HOLDER NAME</b>", cell_bold), Paragraph(f_txt(['A/C HOLDER NAME', 'ACCOUNT HOLDER NAME']), cell_norm)],
                [Paragraph("<b>RELATION WITH STUDENT</b>", cell_bold), Paragraph(f_txt(['RELATION OF A/C HOLDER WITH STUDENT', 'RELATION']), cell_norm),
                 Paragraph("<b>A/C HOLDER AADHAR</b>", cell_bold), Paragraph(f_txt(['A/C HOLDER Aadhaar NUMBER', 'A/C HOLDER AADHAR NUMBER', 'HOLDER AADHAR']), cell_norm)],
                [Paragraph("<b>SAME FAMILY MEMBER</b>", cell_bold), Paragraph(f_txt(['SAME FAMILY']), cell_norm),
                 Paragraph("<b>CWSN (YES/NO)</b>", cell_bold), Paragraph(f_txt(['CWSN (YES/NO)', 'CWSN']), cell_norm)]
            ]
            t_bank = Table(bank_grid, colWidths=[120, 160, 150, 135], rowHeights=[20]*4)
            t_bank.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 1, GRID_LINE), 
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('BACKGROUND', (0,0), (0,-1), colors.HexColor("#F9F9F9")), 
                ('BACKGROUND', (2,0), (2,-1), colors.HexColor("#F9F9F9")),
                ('LEFTPADDING', (0,0), (-1,-1), 6)
            ]))
            story.append(t_bank)
            story.append(Spacer(1, 4))
            
            # --- SECTION 4: ENCLOSED ATTACHMENTS STRIP ---
            s4_data = [[Paragraph("<b>ENCLOSED ATTACHMENTS</b>", strip_style)]]
            t_s4 = Table(s4_data, colWidths=[565], rowHeights=[18])
            t_s4.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), STRIP_GREY), 
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), 
                ('ALIGN', (0,0), (-1,-1), 'CENTER')
            ]))
            story.append(t_s4)
            story.append(Spacer(1, 4))
            
            enclosed_grid = [
                [Paragraph("1 - STUDENT'S AADHAR COPY", cell_norm), Paragraph("[  ]", ParagraphStyle('Chk', fontName='Helvetica', fontSize=10, alignment=2))],
                [Paragraph("2 - FATHER/MOTHER'S AADHAR COPY", cell_norm), Paragraph("[  ]", ParagraphStyle('Chk', fontName='Helvetica', fontSize=10, alignment=2))],
                [Paragraph("3 - BANK PASSBOOK COPY", cell_norm), Paragraph("[  ]", ParagraphStyle('Chk', fontName='Helvetica', fontSize=10, alignment=2))],
                [Paragraph("4 - STUDENT'S PHOTOGRAPH", cell_norm), Paragraph("[  ]", ParagraphStyle('Chk', fontName='Helvetica', fontSize=10, alignment=2))]
            ]
            t_enc = Table(enclosed_grid, colWidths=[450, 115], rowHeights=[18]*4)
            t_enc.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 0.5, colors.lightgrey), 
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), 
                ('LEFTPADDING', (0,0), (-1,-1), 8), 
                ('RIGHTPADDING', (1,0), (1,-1), 15)
            ]))
            story.append(t_enc)
            story.append(Spacer(1, 35))
            
            # --- SECTION 5: SIGNATURE MATRIX ROW ---
            from datetime import datetime
            current_date_text = datetime.today().strftime('%d-%m-%Y')
            sig_data = [
                [Paragraph(f"<b>DATE - {current_date_text}</b>", ParagraphStyle('D_L', fontName='Helvetica-Bold', fontSize=10, alignment=0)),
                 Paragraph("<b>PARENT'S SIGNATURE</b>", ParagraphStyle('P_C', fontName='Helvetica-Bold', fontSize=10, alignment=1)),
                 Paragraph("<b>PRINCIPAL'S SIGNATURE</b><br/>(With School Seal)", ParagraphStyle('Pr_R', fontName='Helvetica-Bold', fontSize=10, alignment=2))]
            ]
            t_sig = Table(sig_data, colWidths=[150, 220, 195], rowHeights=[35])
            t_sig.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'BOTTOM')]))
            story.append(t_sig)
            
            # --- CANVAS DRAW HOOK FOR BORDER, WATERMARK & ACTIVE PHOTO TRACKER ---
            def draw_registration_border_watermark(canvas, document):
                import os
                canvas.saveState()
                canvas.setStrokeColor(HEADER_MAROON); canvas.setLineWidth(2); canvas.rect(8, 8, 579, 826) 
                canvas.setStrokeColor(OFFICIAL_BLUE); canvas.setLineWidth(0.8); canvas.rect(11, 11, 573, 820)
                
                if os.path.exists(get_exe_safe_path("logo.png")):
                    try:
                        canvas.setFillAlpha(0.08) 
                        canvas.drawImage(get_exe_safe_path("logo.png"), 172, 296, width=250, height=250, mask='auto')
                        canvas.setFillAlpha(1.0)
                    except: pass
                    
                # 📸 पासपोर्ट आकार का फिक्स अलाइनमेंट हुक (35mm × 45mm)
                try:
                    photo_file_path = ""
                    sr_widget_val = ""
                    
                    for k, v in self.fields.items():
                        if "sr" in k.lower() or "admission" in k.lower():
                            sr_widget_val = v.text.strip().replace('.0', ''); break
                            
                    if sr_widget_val:
                        extensions = ['.jpg', '.png', '.jpeg', '.bmp']
                        possible_paths = []
                        for ext in extensions:
                            possible_paths.append(os.path.join(PHOTO_DIR, f"{sr_widget_val}{ext}"))
                            possible_paths.append(os.path.join(PHOTO_DIR, f"student_{sr_widget_val}{ext}"))
                            possible_paths.append(os.path.join(os.getcwd(), f"{sr_widget_val}{ext}"))
                            
                        for path in possible_paths:
                            if os.path.exists(path):
                                photo_file_path = path; break
                                
                    if (not photo_file_path or not os.path.exists(photo_file_path)):
                        if hasattr(self, 'selected_photo_path') and self.selected_photo_path and os.path.exists(str(self.selected_photo_path).strip()):
                            photo_file_path = str(self.selected_photo_path).strip()
                        elif hasattr(self, 'image_path') and self.image_path and os.path.exists(str(self.image_path).strip()):
                            photo_file_path = str(self.image_path).strip()
                    
                    # 📐 पासपोर्ट आकार ग्रिड पैरामीटर्स (X=455, Y=430 पर एकदम सुरक्षित लॉक)
                    box_x = 455
                    box_y = 430
                    box_w = 35 * mm  # ~99.2 pt
                    box_h = 45 * mm  # ~127.5 pt
                    
                    # पहले काला पासपोर्ट बॉक्स बॉर्डर बनाएं
                    canvas.setStrokeColor(colors.black)
                    canvas.setLineWidth(1.2)
                    canvas.rect(box_x, box_y, box_w, box_h)
                    
                    if photo_file_path and os.path.exists(photo_file_path):
                        # बॉक्स के ठीक अंदर असली फ़ोटो ड्रा करें
                        canvas.drawImage(photo_file_path, box_x + 1, box_y + 1, width=box_w - 2, height=box_h - 2, mask='auto')
                    else:
                        # यदि फ़ोटो नहीं है, तो बॉक्स के अंदर टेक्स्ट लिखें
                        canvas.setFont("Helvetica-Bold", 8)
                        canvas.setFillColor(colors.HexColor("#666655"))
                        canvas.drawCentredString(box_x + (box_w/2), box_y + (box_h/2) + 5, "PASSPORT")
                        canvas.drawCentredString(box_x + (box_w/2), box_y + (box_h/2) - 5, "PHOTO")
                except Exception as img_err:
                    print("Admission Canvas Photo Sync Error:", str(img_err))
                    
                canvas.restoreState()
                
            doc.build(story, onFirstPage=draw_registration_border_watermark)
            self.popup('Print Engine', f"परिषदीय स्कूल एडमिशन फॉर्म सफलतापूर्वक तैयार!\nसहेजा गया: {pdf_filename}")
            
            import platform
            if platform.system() == "Windows":
                open_file_cross_platform(pdf_filename)
                try:
                    open_file_cross_platform(pdf_filename, "print") 
                except Exception as print_hardware_err:
                    print("Printer Hardware Connection Check Log:", str(print_hardware_err))
            else:
                open_file_cross_platform(pdf_filename)
        except Exception as e:
            self.popup('Print Error', f"ReportLab Interruption: {str(e)}")
    
    # 📋 🖨️ [CLASS-WISE ACTIVE STUDENT REGISTER PDF WITH SIGN COLUMN]
    def open_class_wise_student_pdf_popup(self, instance):
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.label import Label
        from kivy.uix.button import Button
        from kivy.uix.popup import Popup

        is_mob = (kivy_platform != 'win')
        pl = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 18, spacing=dp(12))

        lbl_h = Label(
            text='Select Class to Print Active Student List:',
            color=(1, 1, 1, 1),
            bold=True,
            font_size=sp(14) if is_mob else 13.5,
            size_hint_y=None,
            height=dp(28),
            halign='center'
        )
        lbl_h.bind(size=lbl_h.setter('text_size'))
        pl.add_widget(lbl_h)

        cls_spin = CustomSpinner(
            text='All Classes',
            values=('All Classes', 'Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5'),
            size_hint_y=None,
            height=dp(44) if is_mob else 38
        )
        pl.add_widget(cls_spin)

        # मोबाइल पर 2x2 ग्रिड ताकि कोई भी बटन आपस में न टकराए
        b_row = GridLayout(
            cols=2 if is_mob else 4,
            spacing=dp(10),
            size_hint_y=None,
            height=dp(98) if is_mob else 40
        )

        def _make_clean_pop_btn(txt, bg_clr):
            b = Button(
                text=txt,
                background_normal='',
                background_color=bg_clr,
                bold=True,
                font_size=sp(12) if is_mob else 11.5,
                halign='center',
                valign='middle'
            )
            b.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(8), None)))
            return b

        btn_gen = _make_clean_pop_btn('CLASS WISE LIST', (0.05, 0.55, 0.2, 1))
        btn_no_adh = _make_clean_pop_btn('NO AADHAAR', (0.82, 0.35, 0.05, 1))
        btn_no_apr = _make_clean_pop_btn('NO APAAR ID', (0.45, 0.15, 0.65, 1))
        btn_can = _make_clean_pop_btn('CANCEL', (0.75, 0.15, 0.15, 1))

        b_row.add_widget(btn_gen)
        b_row.add_widget(btn_no_adh)
        b_row.add_widget(btn_no_apr)
        b_row.add_widget(btn_can)
        pl.add_widget(b_row)

        pop = Popup(
            title='Class-Wise Student Register Print',
            content=pl,
            size_hint=(0.94, 0.48) if is_mob else (0.56, 0.36),
            auto_dismiss=False,
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_can.bind(on_press=pop.dismiss)

        def _start_print(x):
            sel_cls = cls_spin.text.strip()
            pop.dismiss()
            self.generate_class_wise_student_list_pdf(sel_cls)

        def _start_no_aadhaar_print(x):
            sel_cls = cls_spin.text.strip()
            pop.dismiss()
            self.generate_students_without_aadhaar_pdf(sel_cls)

        def _start_no_apaar_print(x):
            sel_cls = cls_spin.text.strip()
            pop.dismiss()
            self.generate_students_without_apaar_pdf(sel_cls)

        btn_gen.bind(on_press=_start_print)
        btn_no_adh.bind(on_press=_start_no_aadhaar_print)
        btn_no_apr.bind(on_press=_start_no_apaar_print)
        pop.open()

    # 🪪 [STUDENT ID CARD GENERATOR POPUP]: सिंगल छात्र या पूरी क्लास के ID कार्ड बनाना
    def load_id_card_view(self, instance=None):
        is_mob = (kivy_platform != 'win')
        pl = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 18, spacing=dp(10))

        lbl1 = Label(
            text='[OPTION 1] Single Student ID Card (Enter SR No.):',
            color=(1, 1, 0.7, 1),
            bold=True,
            font_size=sp(13) if is_mob else 13,
            size_hint_y=None,
            height=dp(24),
            halign='left'
        )
        lbl1.bind(size=lbl1.setter('text_size'))
        pl.add_widget(lbl1)

        row_single = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(42) if is_mob else 38)
        in_sr = CustomText(hint_text='Enter SR No. (e.g. 105)', only_digits=True, multiline=False, size_hint_x=0.58)
        btn_single = Button(text='PRINT SINGLE ID', size_hint_x=0.42, background_normal='', background_color=(0.05, 0.55, 0.25, 1), bold=True, font_size=sp(12) if is_mob else 12)
        row_single.add_widget(in_sr)
        row_single.add_widget(btn_single)
        pl.add_widget(row_single)

        lbl2 = Label(
            text='[OPTION 2] Bulk Class-Wise ID Cards (A4 Print Sheet):',
            color=(0.7, 0.95, 1, 1),
            bold=True,
            font_size=sp(13) if is_mob else 13,
            size_hint_y=None,
            height=dp(24),
            halign='left'
        )
        lbl2.bind(size=lbl2.setter('text_size'))
        pl.add_widget(lbl2)

        row_bulk = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(42) if is_mob else 38)
        sp_cls = CustomSpinner(text='All Classes', values=('All Classes', 'Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5'), size_hint_x=0.58)
        btn_bulk = Button(text='PRINT CLASS IDs', size_hint_x=0.42, background_normal='', background_color=(0.08, 0.42, 0.78, 1), bold=True, font_size=sp(12) if is_mob else 12)
        row_bulk.add_widget(sp_cls)
        row_bulk.add_widget(btn_bulk)
        pl.add_widget(row_bulk)

        btn_cls = Button(text='CLOSE', background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, size_hint_y=None, height=dp(42) if is_mob else 38)
        pl.add_widget(btn_cls)

        pop = Popup(
            title='Student Identity Card (ID Card) Generator',
            content=pl,
            size_hint=(0.94, 0.54) if is_mob else (0.52, 0.46),
            auto_dismiss=False,
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_cls.bind(on_press=pop.dismiss)

        def _run_single(x):
            sr_q = in_sr.text.strip()
            if not sr_q:
                self.popup('Alert', 'Please enter Student SR No. first!')
                return
            pop.dismiss()
            self.generate_student_id_cards_pdf(target_sr=sr_q)

        def _run_bulk(x):
            c_q = sp_cls.text.strip()
            pop.dismiss()
            self.generate_student_id_cards_pdf(target_class=c_q)

        btn_single.bind(on_press=_run_single)
        btn_bulk.bind(on_press=_run_bulk)
        pop.open()
    
    def generate_student_id_cards_pdf(self, target_sr=None, target_class='All Classes'):
        import os
        from datetime import datetime
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas as pdf_canvas
        from reportlab.lib import colors

        if not os.path.exists(EXCEL_FILE):
            self.popup('Alert', 'Student Database (Student_Database.xlsx) not found!')
            return

        try:
            all_students = self._get_fast_excel_records(EXCEL_FILE) if hasattr(self, '_get_fast_excel_records') else []
            if not all_students:
                df_st = pd.read_excel(EXCEL_FILE, dtype=str)
                all_students = [dict(r) for _, r in df_st.iterrows()]

            tc_srs = self._get_tc_issued_sr_set() if hasattr(self, '_get_tc_issued_sr_set') else set()
            now = datetime.today()
            curr_yr = now.year if now.month >= 4 else (now.year - 1)
            curr_sess_str = f"{curr_yr}-{curr_yr+1}"

            selected_students = []
            for row in all_students:
                r_name = str(row.get('NAME', '')).strip()
                if not r_name or r_name.lower() in ['nan', 'none']:
                    continue

                sr_clean = str(row.get('SR NO', '')).strip().split('.')[0].strip()
                if target_sr:
                    if sr_clean == str(target_sr).strip():
                        selected_students.append(row)
                        break
                else:
                    if hasattr(self, '_is_student_active_in_session'):
                        if not self._is_student_active_in_session(row, curr_sess_str, tc_srs):
                            continue
                    r_cls = str(row.get('CLASS', '')).strip().lower()
                    t_cls = target_class.strip().lower()
                    if t_cls != 'all classes' and r_cls != t_cls and r_cls.replace('class', '').strip() != t_cls.replace('class', '').strip():
                        continue
                    selected_students.append(row)

            if not selected_students:
                self.popup('Not Found', 'No matching active student found for ID Card!')
                return

            tag = f"SR_{target_sr}" if target_sr else target_class.replace(' ', '_')
            out_pdf = f"Student_ID_Cards_{tag}_{curr_sess_str.replace('-', '_')}.pdf"
            c = pdf_canvas.Canvas(out_pdf, pagesize=A4)
            page_w, page_h = A4

            # प्रत्येक ID Card का मानक आकार: 88mm चौड़ाई x 56mm ऊँचाई (A4 पर 2x4 = 8 कार्ड प्रति पेज)
            card_w = 88 * mm
            card_h = 56 * mm
            margin_x = 13 * mm
            margin_top = 15 * mm
            gap_x = 8 * mm
            gap_y = 8 * mm

            basic_logo = get_exe_safe_path('basic.png')
            school_logo = get_exe_safe_path('logo.png')

            for idx, st in enumerate(selected_students):
                if idx > 0 and idx % 8 == 0:
                    c.showPage()

                pos_on_page = idx % 8
                col_i = pos_on_page % 2
                row_i = pos_on_page // 2

                x0 = margin_x + col_i * (card_w + gap_x)
                y0 = page_h - margin_top - (row_i + 1) * card_h - row_i * gap_y

                # 1. बाहरी कटिंग बॉर्डर और मुख्य कार्ड फ़्रेम
                c.saveState()
                c.setDash(2, 2)
                c.setStrokeColor(colors.grey)
                c.setLineWidth(0.5)
                c.rect(x0 - 2, y0 - 2, card_w + 4, card_h + 4)
                c.setDash()

                c.setFillColor(colors.white)
                c.setStrokeColor(colors.HexColor("#0A3663"))
                c.setLineWidth(1.2)
                c.roundRect(x0, y0, card_w, card_h, 4, fill=1, stroke=1)

                # 2. ऊपरी हेडर पट्टी (गहरा नीला)
                hdr_h = 13 * mm
                c.setFillColor(colors.HexColor("#0A3663"))
                c.roundRect(x0, y0 + card_h - hdr_h, card_w, hdr_h, 4, fill=1, stroke=0)
                c.rect(x0, y0 + card_h - hdr_h, card_w, 4, fill=1, stroke=0)

                if os.path.exists(basic_logo):
                    try:
                        c.drawImage(basic_logo, x0 + 2*mm, y0 + card_h - 11*mm, width=9*mm, height=9*mm, mask='auto')
                    except Exception:
                        pass
                if os.path.exists(school_logo):
                    try:
                        c.drawImage(school_logo, x0 + card_w - 11*mm, y0 + card_h - 11*mm, width=9*mm, height=9*mm, mask='auto')
                        c.saveState()
                        c.setFillAlpha(0.06)
                        c.drawImage(school_logo, x0 + card_w/2 - 14*mm, y0 + 6*mm, width=28*mm, height=28*mm, mask='auto')
                        c.restoreState()
                    except Exception:
                        pass

                c.setFillColor(colors.HexColor("#FFD700"))
                c.setFont("Helvetica-Bold", 7.8)
                c.drawCentredString(x0 + card_w / 2, y0 + card_h - 5*mm, "PRIMARY SCHOOL PANAUTA")
                c.setFillColor(colors.white)
                c.setFont("Helvetica-Bold", 5.8)
                c.drawCentredString(x0 + card_w / 2, y0 + card_h - 8.3*mm, "WAZIRGANJ, BUDAUN | UDISE: 09191204201")
                c.setFillColor(colors.HexColor("#90EE90"))
                c.setFont("Helvetica-Bold", 6)
                c.drawCentredString(x0 + card_w / 2, y0 + card_h - 11.5*mm, f"STUDENT IDENTITY CARD ({curr_sess_str})")

                # 3. बाईं तरफ छात्र की पासपोर्ट फ़ोटो
                px = x0 + 3 * mm
                py = y0 + 13 * mm
                pw = 20 * mm
                ph = 25 * mm
                c.setStrokeColor(colors.HexColor("#0A3663"))
                c.setLineWidth(0.8)
                c.rect(px, py, pw, ph)

                sr_v = str(st.get('SR NO', '')).strip().split('.')[0].strip()
                no_z_sr = sr_v.lstrip('0') or '0'
                st_pic = ""
                for folder in [PHOTO_DIR, 'student_photos', 'Photos']:
                    for c_nm in list(dict.fromkeys([sr_v, no_z_sr])):
                        for ext in ['.jpg', '.jpeg', '.png', '.bmp']:
                            cand = os.path.join(folder, f"{c_nm}{ext}")
                            if os.path.exists(cand):
                                st_pic = cand
                                break
                        if st_pic:
                            break
                    if st_pic:
                        break

                if st_pic:
                    try:
                        c.drawImage(st_pic, px + 0.5, py + 0.5, width=pw - 1, height=ph - 1, mask='auto')
                    except Exception:
                        pass
                else:
                    c.setFillColor(colors.grey)
                    c.setFont("Helvetica-Bold", 6)
                    c.drawCentredString(px + pw/2, py + ph/2, "PHOTO")

                # 4. दाईं तरफ छात्र का विवरण
                def _g(k):
                    v = str(st.get(k, '')).strip()
                    if v.endswith('.0'):
                        v = v[:-2]
                    return '---' if v.lower() in ['', 'nan', 'none'] else v

                tx = x0 + 25.5 * mm
                ty = y0 + card_h - 17.5 * mm
                line_gap = 4.3 * mm

                dob_clean = format_date_dd_mm_yyyy(_g('DATE OF BIRTH (DDMMYYYY)')) or _g('DATE OF BIRTH')
                info_lines = [
                    ("SR No:", f"{sr_v}   |   Class: {_g('CLASS')}"),
                    ("Name:", _g('NAME').upper()[:24]),
                    ("Father:", _g("FATHER'S NAME").upper()[:24]),
                    ("Mother:", _g("MOTHER'S NAME").upper()[:24]),
                    ("D.O.B.:", f"{dob_clean}   |   PEN: {_g('PEN NO')}"),
                    ("Mobile:", _g('MOBILE NUMBER')),
                    ("Address:", _g('ADDRESS').upper()[:26])
                ]

                for l_idx, (lbl_k, val_k) in enumerate(info_lines):
                    curr_y = ty - l_idx * line_gap
                    c.setFillColor(colors.HexColor("#0A3663"))
                    c.setFont("Helvetica-Bold", 6.3)
                    c.drawString(tx, curr_y, lbl_k)
                    c.setFillColor(colors.black)
                    c.setFont("Helvetica-Bold" if l_idx in [0, 1] else "Helvetica", 6.3)
                    c.drawString(tx + 12.5 * mm, curr_y, val_k)

                # 5. निचली पट्टी और प्रधानाध्यापक हस्ताक्षर
                c.setFillColor(colors.HexColor("#E8F5E9"))
                c.rect(x0 + 1, y0 + 1, card_w - 2, 7.5 * mm, fill=1, stroke=0)
                c.setFillColor(colors.HexColor("#1B5E20"))
                c.setFont("Helvetica-Bold", 5.8)
                c.drawString(x0 + 3 * mm, y0 + 3 * mm, "Valid for Session: " + curr_sess_str)
                c.setFillColor(colors.black)
                c.drawRightString(x0 + card_w - 3 * mm, y0 + 3 * mm, "Principal Sign & Seal")
                c.restoreState()

            c.save()
            self.popup('ID Card Ready', f"✅ {len(selected_students)} Student ID Card(s) Generated!\nSaved: {out_pdf}")
            open_file_cross_platform(out_pdf)
        except Exception as ex:
            self.popup('ID Card Error', f"PDF Generation Failed: {str(ex)}")
    
    # 🪪 [UNIVERSAL ID CARD ENGINE]: STAFF, SMC MEMBERS, AUR COOK KE ID CARDS EK HI ENGINE SE
    def generate_role_id_cards_pdf(self, role_type='staff'):
        import os
        from datetime import datetime
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas as pdf_canvas
        from reportlab.lib import colors

        now = datetime.today()
        curr_yr = now.year if now.month >= 4 else (now.year - 1)
        default_sess = f"{curr_yr}-{curr_yr+1}"

        records = []
        if role_type == 'staff':
            db_file = 'Staff_Database.xlsx'
            card_title = f"SCHOOL STAFF IDENTITY CARD ({default_sess})"
            theme_col = colors.HexColor("#0F4C81")
            footer_bg = colors.HexColor("#EBF3FA")
            out_pdf = f"Staff_ID_Cards_{default_sess.replace('-', '_')}.pdf"
            if os.path.exists(db_file):
                df = pd.read_excel(db_file, dtype=str)
                for idx, r in enumerate(df.iterrows(), start=1):
                    row = dict(r[1])
                    nm = str(row.get("TEACHER'S NAME", '')).strip()
                    if not nm or nm.lower() in ['nan', 'none']:
                        continue
                    eid = str(row.get('EHRMS ID', '')).split('.')[0].strip()
                    p_pth = self._find_staff_photo_path(eid, row.get('PHOTO_PATH', ''), nm) if hasattr(self, '_find_staff_photo_path') else ""

                    # आधार के पहले 8 अंक XXXX-XXXX और अंतिम 4 अंक दिखाने का लॉजिक
                    raw_adh = str(row.get('AADHAR NUMBER', '')).split('.')[0].strip()
                    digits_adh = ''.join(filter(str.isdigit, raw_adh))
                    masked_adh = f"XXXX-XXXX-{digits_adh[-4:]}" if len(digits_adh) >= 4 else '---'

                    join_dt = str(row.get('CURRENT SCHOOL JOINING DATE', '---')).strip()
                    if join_dt.lower() in ['', 'nan', 'none']:
                        join_dt = '---'

                    records.append({
                        'photo': p_pth,
                        'valid': default_sess,
                        'lines': [
                            ("Name:", nm.upper()[:24]),
                            ("Post:", str(row.get('DESIGNATION', 'TEACHER')).strip().upper()[:24]),
                            ("EHRMS:", f"{eid}   |   DOB: {str(row.get('DATE OF BIRTH', '---')).strip()}"),
                            ("Joining:", join_dt),
                            ("F/H Name:", str(row.get("FATHER/HUSBAND'S NAME", '---')).strip().upper()[:22]),
                            ("Mobile:", f"{str(row.get('MOBILE NUMBER', '---')).split('.')[0].strip()}  |  UID: {masked_adh}"),
                            ("Address:", str(row.get('ADDRESS', '---')).strip().upper()[:25])
                        ]
                    })

        elif role_type == 'smc':
            db_file = 'SMC_Members_Database.xlsx'
            sess_str = self.smc_session_spinner.text.strip() if hasattr(self, 'smc_session_spinner') else '2026-2028'
            card_title = f"SMC MEMBER IDENTITY CARD ({sess_str})"
            theme_col = colors.HexColor("#1B4F72")
            footer_bg = colors.HexColor("#E8F8F5")
            out_pdf = f"SMC_ID_Cards_{sess_str.replace('-', '_')}.pdf"
            valid_s = {sess_str, '2026-2027', '2026-2028'} if sess_str in ['2026-2027', '2026-2028'] else {sess_str}
            if os.path.exists(db_file):
                df = pd.read_excel(db_file, dtype=str)
                for _, r in df.iterrows():
                    row = dict(r)
                    if str(row.get('Session', '')).strip() not in valid_s:
                        continue
                    nm = str(row.get('Member Name', '')).strip()
                    if not nm or nm.lower() in ['nan', 'none']:
                        continue
                    raw_p = str(row.get('Photo Path', '')).strip()
                    p_pth = resolve_local_photo_path(raw_p, 'SMC_Photos') if 'resolve_local_photo_path' in globals() else (raw_p if os.path.exists(raw_p) else '')
                    sno_v = str(row.get('S.No.', '')).split('.')[0].strip()
                    ch_nm = str(row.get("Parent's Child Name", '---')).strip().upper()[:14]
                    ch_cl = str(row.get("Parent's Child Class", '')).strip()

                    # आधार मास्किंग (XXXX-XXXX-1234)
                    raw_adh = str(row.get('Aadhaar No', '')).split('.')[0].strip()
                    digits_adh = ''.join(filter(str.isdigit, raw_adh))
                    masked_adh = f"XXXX-XXXX-{digits_adh[-4:]}" if len(digits_adh) >= 4 else '---'

                    records.append({
                        'photo': p_pth,
                        'valid': sess_str,
                        'lines': [
                            ("Sr. No.:", f"{sno_v}   |   Type: {str(row.get('Member Type', 'Elected')).strip()}"),
                            ("Name:", nm.upper()[:24]),
                            ("Post:", str(row.get('Designation', 'Member')).strip().upper()[:24]),
                            ("F/H Name:", str(row.get("Father's / Husband's Name", '---')).strip().upper()[:22]),
                            ("Child:", f"{ch_nm} ({ch_cl})"),
                            ("Mobile:", str(row.get('Mobile No', '---')).split('.')[0].strip()),
                            ("Aadhaar:", masked_adh)
                        ]
                    })

        elif role_type == 'cook':
            db_file = 'Cook_Members_Database.xlsx'
            sess_str = self.cook_session_spinner.text.strip() if hasattr(self, 'cook_session_spinner') else default_sess
            card_title = f"MDM COOK-CUM-HELPER ID CARD ({sess_str})"
            theme_col = colors.HexColor("#7A3E00")
            footer_bg = colors.HexColor("#FFF8E7")
            out_pdf = f"Cook_ID_Cards_{sess_str.replace('-', '_')}.pdf"
            valid_c = {sess_str, '2026-2027', '2026-2028'} if sess_str in ['2026-2027', '2026-2028'] else {sess_str}
            if os.path.exists(db_file):
                df = pd.read_excel(db_file, dtype=str)
                for idx, (_, r) in enumerate(df.iterrows(), start=1):
                    row = dict(r)
                    if str(row.get('Session', '')).strip() not in valid_c:
                        continue
                    nm = str(row.get('Cook Name', '')).strip()
                    if not nm or nm.lower() in ['nan', 'none']:
                        continue

                    raw_p = str(row.get('Photo Path', '')).strip()
                    p_pth = ""
                    if raw_p and raw_p.lower() not in ['nan', 'none']:
                        if os.path.exists(raw_p):
                            p_pth = raw_p
                        else:
                            base_fn = os.path.basename(raw_p.replace('\\', '/'))
                            for f_dir in ['Cook_Photos', 'cook_photos', os.getcwd()]:
                                cand = os.path.join(f_dir, base_fn)
                                if os.path.exists(cand):
                                    p_pth = cand
                                    break

                    if not p_pth and os.path.exists('Cook_Photos'):
                        c_nm = ''.join(c for c in nm.replace(' ', '_') if c.isalnum() or c == '_')
                        if c_nm:
                            for fn in os.listdir('Cook_Photos'):
                                if c_nm.lower() in fn.lower() and fn.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                                    p_pth = os.path.join('Cook_Photos', fn)
                                    break

                    # आधार मास्किंग (XXXX-XXXX-1234)
                    raw_adh = str(row.get('Aadhar No', '')).split('.')[0].strip()
                    digits_adh = ''.join(filter(str.isdigit, raw_adh))
                    masked_adh = f"XXXX-XXXX-{digits_adh[-4:]}" if len(digits_adh) >= 4 else '---'

                    records.append({
                        'photo': p_pth,
                        'valid': sess_str,
                        'lines': [
                            ("S.No.:", f"{idx}   |   Post: MDM COOK-CUM-HELPER"),
                            ("Name:", nm.upper()[:24]),
                            ("Husband:", str(row.get("Husband's Name", '---')).strip().upper()[:23]),
                            ("D.O.B.:", f"{str(row.get('DOB', '---')).strip()}   |   Gender: {str(row.get('Gender', 'Female')).strip()}"),
                            ("Mobile:", str(row.get('Mobile No', '---')).split('.')[0].strip()),
                            ("Aadhaar:", masked_adh),
                            ("Bank A/C:", str(row.get('Account No', '---')).split('.')[0].strip())
                        ]
                    })

        if not records:
            self.popup('No Records', f'No {role_type.upper()} records found to generate ID Cards!')
            return

        try:
            c = pdf_canvas.Canvas(out_pdf, pagesize=A4)
            page_w, page_h = A4
            card_w, card_h = 88 * mm, 56 * mm
            margin_x, margin_top = 13 * mm, 15 * mm
            gap_x, gap_y = 8 * mm, 8 * mm

            basic_logo = get_exe_safe_path('basic.png')
            school_logo = get_exe_safe_path('logo.png')

            for idx, rec in enumerate(records):
                if idx > 0 and idx % 8 == 0:
                    c.showPage()

                pos = idx % 8
                x0 = margin_x + (pos % 2) * (card_w + gap_x)
                y0 = page_h - margin_top - ((pos // 2) + 1) * card_h - (pos // 2) * gap_y

                c.saveState()
                c.setDash(2, 2); c.setStrokeColor(colors.grey); c.setLineWidth(0.5)
                c.rect(x0 - 2, y0 - 2, card_w + 4, card_h + 4)
                c.setDash()

                c.setFillColor(colors.white); c.setStrokeColor(theme_col); c.setLineWidth(1.2)
                c.roundRect(x0, y0, card_w, card_h, 4, fill=1, stroke=1)

                hdr_h = 13 * mm
                c.setFillColor(theme_col)
                c.roundRect(x0, y0 + card_h - hdr_h, card_w, hdr_h, 4, fill=1, stroke=0)
                c.rect(x0, y0 + card_h - hdr_h, card_w, 4, fill=1, stroke=0)

                if os.path.exists(basic_logo):
                    try: c.drawImage(basic_logo, x0 + 2*mm, y0 + card_h - 11*mm, width=9*mm, height=9*mm, mask='auto')
                    except Exception: pass
                if os.path.exists(school_logo):
                    try:
                        c.drawImage(school_logo, x0 + card_w - 11*mm, y0 + card_h - 11*mm, width=9*mm, height=9*mm, mask='auto')
                        c.saveState(); c.setFillAlpha(0.06)
                        c.drawImage(school_logo, x0 + card_w/2 - 14*mm, y0 + 6*mm, width=28*mm, height=28*mm, mask='auto')
                        c.restoreState()
                    except Exception: pass

                c.setFillColor(colors.HexColor("#FFD700")); c.setFont("Helvetica-Bold", 7.8)
                c.drawCentredString(x0 + card_w / 2, y0 + card_h - 5*mm, "PRIMARY SCHOOL PANAUTA")
                c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 5.8)
                c.drawCentredString(x0 + card_w / 2, y0 + card_h - 8.3*mm, "WAZIRGANJ, BUDAUN | UDISE: 09191204201")
                c.setFillColor(colors.HexColor("#90EE90")); c.setFont("Helvetica-Bold", 5.8)
                c.drawCentredString(x0 + card_w / 2, y0 + card_h - 11.5*mm, card_title)

                px, py, pw, ph = x0 + 3 * mm, y0 + 13 * mm, 20 * mm, 25 * mm
                c.setStrokeColor(theme_col); c.setLineWidth(0.8); c.rect(px, py, pw, ph)
                if rec['photo'] and os.path.exists(rec['photo']):
                    try:
                        c.drawImage(rec['photo'], px + 0.5, py + 0.5, width=pw - 1, height=ph - 1, mask='auto')
                    except Exception:
                        pass
                else:
                    c.setFillColor(colors.grey); c.setFont("Helvetica-Bold", 6)
                    c.drawCentredString(px + pw/2, py + ph/2, "PHOTO")

                tx, ty = x0 + 25.5 * mm, y0 + card_h - 17.5 * mm
                for l_idx, (lbl_k, val_k) in enumerate(rec['lines']):
                    curr_y = ty - l_idx * (4.3 * mm)
                    c.setFillColor(theme_col); c.setFont("Helvetica-Bold", 6.2)
                    c.drawString(tx, curr_y, lbl_k)
                    c.setFillColor(colors.black); c.setFont("Helvetica-Bold" if l_idx in [0, 1] else "Helvetica", 6.2)
                    c.drawString(tx + 13.5 * mm, curr_y, val_k)

                c.setFillColor(footer_bg); c.rect(x0 + 1, y0 + 1, card_w - 2, 7.5 * mm, fill=1, stroke=0)
                c.setFillColor(theme_col); c.setFont("Helvetica-Bold", 5.8)
                c.drawString(x0 + 3 * mm, y0 + 3 * mm, f"Session: {rec['valid']}")
                c.setFillColor(colors.black)
                c.drawRightString(x0 + card_w - 3 * mm, y0 + 3 * mm, "Headmaster Sign & Seal")
                c.restoreState()

            c.save()
            self.popup('ID Cards Ready', f"✅ {len(records)} {role_type.upper()} ID Card(s) Generated!\nSaved: {out_pdf}")
            open_file_cross_platform(out_pdf)
        except Exception as ex:
            self.popup('ID Card Error', f"PDF Generation Failed: {str(ex)}")

    def generate_class_wise_student_list_pdf(self, target_class='All Classes'):
        import os
        from datetime import datetime
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors

        if not os.path.exists(EXCEL_FILE):
            self.popup('Alert', 'Student Database (Student_Database.xlsx) not found!')
            return

        try:
            all_students = self._get_fast_excel_records(EXCEL_FILE) if hasattr(self, '_get_fast_excel_records') else []
            if not all_students:
                df_st = pd.read_excel(EXCEL_FILE, dtype=str)
                all_students = [dict(r) for _, r in df_st.iterrows()]

            tc_srs = self._get_tc_issued_sr_set() if hasattr(self, '_get_tc_issued_sr_set') else set()
            now = datetime.today()
            curr_yr = now.year if now.month >= 4 else (now.year - 1)
            curr_sess_str = f"{curr_yr}-{curr_yr+1}"

            filtered_students = []
            target_cls_low = target_class.strip().lower()
            target_cls_num = target_cls_low.replace('class', '').strip()

            for row in all_students:
                r_name = str(row.get('NAME', '')).strip()
                if not r_name or r_name.lower() in ['nan', 'none']:
                    continue

                if hasattr(self, '_is_student_active_in_session'):
                    if not self._is_student_active_in_session(row, curr_sess_str, tc_srs):
                        continue
                else:
                    r_sr_chk = str(row.get('SR NO', '')).strip().split('.')[0].lstrip('0') or '0'
                    st_stat = str(row.get('STUDENT STATUS', row.get('STATUS', ''))).strip().upper()
                    if r_sr_chk in tc_srs or any(k in st_stat for k in ['TC', 'LEFT', 'PASSOUT', 'PASSED OUT', 'INACTIVE']):
                        continue

                r_cls_raw = str(row.get('CLASS', '')).strip()
                r_cls_low = r_cls_raw.lower()
                r_cls_num = r_cls_low.replace('class', '').strip()

                if target_cls_low != 'all classes':
                    if r_cls_low != target_cls_low and r_cls_num != target_cls_num:
                        continue

                filtered_students.append(row)

            if not filtered_students:
                self.popup('No Records', f'No active students found for {target_class}!')
                return

            def _sort_key(item):
                c_s = str(item.get('CLASS', '')).lower().replace('class', '').strip()
                c_n = int(c_s) if c_s.isdigit() else 99
                sr_s = str(item.get('SR NO', '')).split('.')[0].strip()
                sr_n = int(sr_s) if sr_s.isdigit() else 99999
                return (c_n, sr_n)

            filtered_students.sort(key=_sort_key)

            clean_cls_tag = target_class.replace(' ', '_')
            out_pdf = f"Student_Class_List_{clean_cls_tag}_{curr_sess_str.replace('-', '_')}.pdf"
            doc_pdf = SimpleDocTemplate(out_pdf, pagesize=A4, rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=18)
            story = []

            NAVY_THEME = colors.HexColor("#0A3663")
            LIGHT_BLUE = colors.HexColor("#F2F7FB")

            h_main = ParagraphStyle('H_M_CL', fontName='Helvetica-Bold', fontSize=14, leading=18, textColor=NAVY_THEME, alignment=1)
            h_sub = ParagraphStyle('H_S_CL', fontName='Helvetica-Bold', fontSize=9.5, leading=13, textColor=colors.black, alignment=1)
            th_style = ParagraphStyle('T_H_CL', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.white, alignment=1)
            td_bold = ParagraphStyle('T_B_CL', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.black, alignment=1)
            td_left = ParagraphStyle('T_L_CL', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.black, alignment=0)
            td_norm = ParagraphStyle('T_N_CL', fontName='Helvetica', fontSize=7.5, leading=9.5, textColor=colors.black, alignment=1)

            story.append(Spacer(1, 6))
            story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_main))
            story.append(Paragraph(f"<b>CLASS-WISE STUDENT REGISTER  •  {target_class.upper()}  •  SESSION: {curr_sess_str}</b>", h_sub))
            story.append(Spacer(1, 10))
            headers = [
                Paragraph("<b>S.No</b>", th_style),
                Paragraph("<b>SR NO</b>", th_style),
                Paragraph("<b>STUDENT NAME</b>", th_style),
                Paragraph("<b>FATHER'S NAME</b>", th_style),
                Paragraph("<b>MOTHER'S NAME</b>", th_style),
                Paragraph("<b>D.O.B.</b>", th_style),
                Paragraph("<b>CLASS</b>", th_style),
                Paragraph("<b>MOBILE NO</b>", th_style),
                Paragraph("<b>SIGN</b>", th_style)
            ]
            table_rows = [headers]

            for idx, st in enumerate(filtered_students, start=1):
                def _val(k):
                    v = str(st.get(k, '')).strip()
                    if v.endswith('.0'):
                        v = v[:-2]
                    return '---' if v.lower() in ['', 'nan', 'none'] else v

                sr_v = _val('SR NO')
                nm_v = _val('NAME').upper()
                fn_v = _val("FATHER'S NAME").upper()
                mn_v = _val("MOTHER'S NAME").upper()
                cls_v = _val('CLASS').upper()

                dob_raw = _val('DATE OF BIRTH (DDMMYYYY)')
                if dob_raw == '---':
                    dob_raw = _val('DATE OF BIRTH')
                c_dt = dob_raw.replace('-', '').replace('/', '').strip()
                if len(c_dt) == 8 and c_dt.isdigit():
                    dob_v = f"{c_dt[0:2]}-{c_dt[2:4]}-{c_dt[4:8]}"
                elif len(c_dt) == 7 and c_dt.isdigit():
                    dob_v = f"0{c_dt[0]}-{c_dt[1:3]}-{c_dt[3:7]}"
                else:
                    dob_v = dob_raw

                mob_v = _val('MOBILE NUMBER')
                if mob_v == '---':
                    mob_v = _val('MOBILE NO')

                table_rows.append([
                    Paragraph(str(idx), td_bold),
                    Paragraph(sr_v, td_bold),
                    Paragraph(nm_v, td_left),
                    Paragraph(fn_v, td_norm),
                    Paragraph(mn_v, td_norm),
                    Paragraph(dob_v, td_norm),
                    Paragraph(cls_v, td_bold),
                    Paragraph(mob_v, td_norm),
                    Paragraph("", td_norm)
                ])

            # Portrait A4 के लिए कुल चौड़ाई 565pt (26+38+95+92+88+54+42+60+70 = 565)
            t_list = Table(table_rows, colWidths=[26, 38, 95, 92, 88, 54, 42, 60, 70], repeatRows=1)
            st_rules = [
                ('GRID', (0, 0), (-1, -1), 0.7, colors.HexColor("#4A4A4A")),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BACKGROUND', (0, 0), (-1, 0), NAVY_THEME),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (2, 1), (2, -1), 'LEFT'),
                ('LEFTPADDING', (2, 1), (2, -1), 4),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4)
            ]
            for i in range(1, len(table_rows)):
                if i % 2 == 0:
                    st_rules.append(('BACKGROUND', (0, i), (-1, i), LIGHT_BLUE))
            t_list.setStyle(TableStyle(st_rules))
            story.append(t_list)
            story.append(Spacer(1, 28))

            t_sig = Table(
                [
                    [Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)],
                    [Paragraph("CLASS TEACHER SIGNATURE", td_bold), Paragraph("HEADMASTER SEAL & SIGNATURE", td_bold)]
                ],
                colWidths=[282.5, 282.5]
            )
            t_sig.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
            story.append(t_sig)

            def draw_first_page_bg(canvas, document):
                canvas.saveState()
                # केवल पहले पेज पर ऊपर दोनों तरफ लोगो (Portrait A4 पोजीशन)
                if os.path.exists(get_exe_safe_path("basic.png")):
                    canvas.drawImage(get_exe_safe_path("basic.png"), 18, 786, width=42, height=40, mask='auto')
                logo_p = get_exe_safe_path("logo.png")
                if os.path.exists(logo_p):
                    canvas.drawImage(logo_p, 535, 786, width=42, height=40, mask='auto')
                    canvas.saveState()
                    canvas.setFillAlpha(0.04)
                    canvas.drawImage(logo_p, 172, 296, width=250, height=250, mask='auto')
                    canvas.restoreState()
                canvas.restoreState()

            def draw_later_pages_bg(canvas, document):
                canvas.saveState()
                # दूसरे और सभी अगले पेजों पर केवल बीच वाला वॉटरमार्क
                logo_p = get_exe_safe_path("logo.png")
                if os.path.exists(logo_p):
                    canvas.setFillAlpha(0.04)
                    canvas.drawImage(logo_p, 172, 296, width=250, height=250, mask='auto')
                canvas.restoreState()

            doc_pdf.build(story, onFirstPage=draw_first_page_bg, onLaterPages=draw_later_pages_bg)
            self.popup('Report Hub', f"Class-Wise Student List (A4 Portrait) Generated!\nTotal Students: {len(filtered_students)}\nSaved: {out_pdf}")
            open_file_cross_platform(out_pdf)
        except Exception as ex:
            self.popup('Print Error', f"PDF Compilation Failed: {str(ex)}")

    # 🆔 🖨️ [STUDENTS WITHOUT AADHAAR LIST PDF - A4 PORTRAIT]
    def generate_students_without_aadhaar_pdf(self, target_class='All Classes'):
        import os
        from datetime import datetime
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors

        if not os.path.exists(EXCEL_FILE):
            self.popup('Alert', 'Student Database (Student_Database.xlsx) not found!')
            return

        try:
            all_students = self._get_fast_excel_records(EXCEL_FILE) if hasattr(self, '_get_fast_excel_records') else []
            if not all_students:
                df_st = pd.read_excel(EXCEL_FILE, dtype=str)
                all_students = [dict(r) for _, r in df_st.iterrows()]

            tc_srs = self._get_tc_issued_sr_set() if hasattr(self, '_get_tc_issued_sr_set') else set()
            now = datetime.today()
            curr_yr = now.year if now.month >= 4 else (now.year - 1)
            curr_sess_str = f"{curr_yr}-{curr_yr+1}"

            no_aadhaar_students = []
            target_cls_low = target_class.strip().lower()
            target_cls_num = target_cls_low.replace('class', '').strip()

            for row in all_students:
                r_name = str(row.get('NAME', '')).strip()
                if not r_name or r_name.lower() in ['nan', 'none']:
                    continue

                # केवल Active Students को शामिल करें
                if hasattr(self, '_is_student_active_in_session'):
                    if not self._is_student_active_in_session(row, curr_sess_str, tc_srs):
                        continue
                else:
                    r_sr_chk = str(row.get('SR NO', '')).strip().split('.')[0].lstrip('0') or '0'
                    st_stat = str(row.get('STUDENT STATUS', row.get('STATUS', ''))).strip().upper()
                    if r_sr_chk in tc_srs or any(k in st_stat for k in ['TC', 'LEFT', 'PASSOUT', 'PASSED OUT', 'INACTIVE']):
                        continue

                r_cls_raw = str(row.get('CLASS', '')).strip()
                r_cls_low = r_cls_raw.lower()
                r_cls_num = r_cls_low.replace('class', '').strip()

                if target_cls_low != 'all classes':
                    if r_cls_low != target_cls_low and r_cls_num != target_cls_num:
                        continue

                # आधार नंबर की जाँच करें (यदि खाली है या 12 अंक नहीं हैं तो सूची में जोड़ें)
                raw_adh = str(row.get('ST Aadhaar NO', row.get('ST AADHAR NO', row.get('AADHAR NUMBER', '')))).strip()
                if raw_adh.endswith('.0'):
                    raw_adh = raw_adh[:-2]
                digits_adh = ''.join(filter(str.isdigit, raw_adh))

                if len(digits_adh) != 12:
                    no_aadhaar_students.append(row)

            if not no_aadhaar_students:
                self.popup('All Complete', f'Great! All active students in {target_class} have valid 12-digit Aadhaar numbers!')
                return

            def _sort_key(item):
                c_s = str(item.get('CLASS', '')).lower().replace('class', '').strip()
                c_n = int(c_s) if c_s.isdigit() else 99
                sr_s = str(item.get('SR NO', '')).split('.')[0].strip()
                sr_n = int(sr_s) if sr_s.isdigit() else 99999
                return (c_n, sr_n)

            no_aadhaar_students.sort(key=_sort_key)

            clean_cls_tag = target_class.replace(' ', '_')
            out_pdf = f"Students_Without_Aadhaar_{clean_cls_tag}_{curr_sess_str.replace('-', '_')}.pdf"
            doc_pdf = SimpleDocTemplate(out_pdf, pagesize=A4, rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=18)
            story = []

            MAROON_THEME = colors.HexColor("#8B0000")
            LIGHT_RED = colors.HexColor("#FDF2F2")

            h_main = ParagraphStyle('H_M_NA', fontName='Helvetica-Bold', fontSize=14, leading=18, textColor=MAROON_THEME, alignment=1)
            h_sub = ParagraphStyle('H_S_NA', fontName='Helvetica-Bold', fontSize=9.5, leading=13, textColor=colors.black, alignment=1)
            th_style = ParagraphStyle('T_H_NA', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.white, alignment=1)
            td_bold = ParagraphStyle('T_B_NA', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.black, alignment=1)
            td_left = ParagraphStyle('T_L_NA', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.black, alignment=0)
            td_norm = ParagraphStyle('T_N_NA', fontName='Helvetica', fontSize=7.5, leading=9.5, textColor=colors.black, alignment=1)

            story.append(Spacer(1, 6))
            story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_main))
            story.append(Paragraph(f"<b>LIST OF STUDENTS WITHOUT AADHAAR NUMBER  •  {target_class.upper()}  •  SESSION: {curr_sess_str}</b>", h_sub))
            story.append(Spacer(1, 10))

            headers = [
                Paragraph("<b>S.No</b>", th_style),
                Paragraph("<b>SR NO</b>", th_style),
                Paragraph("<b>STUDENT NAME</b>", th_style),
                Paragraph("<b>FATHER'S NAME</b>", th_style),
                Paragraph("<b>MOTHER'S NAME</b>", th_style),
                Paragraph("<b>D.O.B.</b>", th_style),
                Paragraph("<b>CLASS</b>", th_style),
                Paragraph("<b>MOBILE NO</b>", th_style),
                Paragraph("<b>REMARK / SIGN</b>", th_style)
            ]
            table_rows = [headers]

            for idx, st in enumerate(no_aadhaar_students, start=1):
                def _val(k):
                    v = str(st.get(k, '')).strip()
                    if v.endswith('.0'):
                        v = v[:-2]
                    return '---' if v.lower() in ['', 'nan', 'none'] else v

                sr_v = _val('SR NO')
                nm_v = _val('NAME').upper()
                fn_v = _val("FATHER'S NAME").upper()
                mn_v = _val("MOTHER'S NAME").upper()
                cls_v = _val('CLASS').upper()

                dob_raw = _val('DATE OF BIRTH (DDMMYYYY)')
                if dob_raw == '---':
                    dob_raw = _val('DATE OF BIRTH')
                c_dt = dob_raw.replace('-', '').replace('/', '').strip()
                if len(c_dt) == 8 and c_dt.isdigit():
                    dob_v = f"{c_dt[0:2]}-{c_dt[2:4]}-{c_dt[4:8]}"
                elif len(c_dt) == 7 and c_dt.isdigit():
                    dob_v = f"0{c_dt[0]}-{c_dt[1:3]}-{c_dt[3:7]}"
                else:
                    dob_v = dob_raw

                mob_v = _val('MOBILE NUMBER')
                if mob_v == '---':
                    mob_v = _val('MOBILE NO')

                table_rows.append([
                    Paragraph(str(idx), td_bold),
                    Paragraph(sr_v, td_bold),
                    Paragraph(nm_v, td_left),
                    Paragraph(fn_v, td_norm),
                    Paragraph(mn_v, td_norm),
                    Paragraph(dob_v, td_norm),
                    Paragraph(cls_v, td_bold),
                    Paragraph(mob_v, td_norm),
                    Paragraph("Aadhaar Pending", td_norm)
                ])

            t_list = Table(table_rows, colWidths=[26, 38, 95, 92, 88, 54, 42, 60, 70], repeatRows=1)
            st_rules = [
                ('GRID', (0, 0), (-1, -1), 0.7, colors.HexColor("#4A4A4A")),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BACKGROUND', (0, 0), (-1, 0), MAROON_THEME),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (2, 1), (2, -1), 'LEFT'),
                ('LEFTPADDING', (2, 1), (2, -1), 4),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4)
            ]
            for i in range(1, len(table_rows)):
                if i % 2 == 0:
                    st_rules.append(('BACKGROUND', (0, i), (-1, i), LIGHT_RED))
            t_list.setStyle(TableStyle(st_rules))
            story.append(t_list)
            story.append(Spacer(1, 28))

            t_sig = Table(
                [
                    [Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)],
                    [Paragraph("CLASS TEACHER SIGNATURE", td_bold), Paragraph("HEADMASTER SEAL & SIGNATURE", td_bold)]
                ],
                colWidths=[282.5, 282.5]
            )
            t_sig.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
            story.append(t_sig)

            def draw_first_page_bg(canvas, document):
                canvas.saveState()
                if os.path.exists(get_exe_safe_path("basic.png")):
                    canvas.drawImage(get_exe_safe_path("basic.png"), 18, 786, width=42, height=40, mask='auto')
                logo_p = get_exe_safe_path("logo.png")
                if os.path.exists(logo_p):
                    canvas.drawImage(logo_p, 535, 786, width=42, height=40, mask='auto')
                    canvas.saveState()
                    canvas.setFillAlpha(0.04)
                    canvas.drawImage(logo_p, 172, 296, width=250, height=250, mask='auto')
                    canvas.restoreState()
                canvas.restoreState()

            def draw_later_pages_bg(canvas, document):
                canvas.saveState()
                logo_p = get_exe_safe_path("logo.png")
                if os.path.exists(logo_p):
                    canvas.setFillAlpha(0.04)
                    canvas.drawImage(logo_p, 172, 296, width=250, height=250, mask='auto')
                canvas.restoreState()

            doc_pdf.build(story, onFirstPage=draw_first_page_bg, onLaterPages=draw_later_pages_bg)
            self.popup('Report Hub', f"Without Aadhaar Student List Generated!\nTotal Pending Students: {len(no_aadhaar_students)}\nSaved: {out_pdf}")
            open_file_cross_platform(out_pdf)
        except Exception as ex:
            self.popup('Print Error', f"PDF Compilation Failed: {str(ex)}")
    
    # 🆔 🖨️ [STUDENTS WITHOUT APAAR ID LIST PDF - A4 PORTRAIT]
    def generate_students_without_apaar_pdf(self, target_class='All Classes'):
        import os
        from datetime import datetime
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors

        if not os.path.exists(EXCEL_FILE):
            self.popup('Alert', 'Student Database (Student_Database.xlsx) not found!')
            return

        try:
            all_students = self._get_fast_excel_records(EXCEL_FILE) if hasattr(self, '_get_fast_excel_records') else []
            if not all_students:
                df_st = pd.read_excel(EXCEL_FILE, dtype=str)
                all_students = [dict(r) for _, r in df_st.iterrows()]

            tc_srs = self._get_tc_issued_sr_set() if hasattr(self, '_get_tc_issued_sr_set') else set()
            now = datetime.today()
            curr_yr = now.year if now.month >= 4 else (now.year - 1)
            curr_sess_str = f"{curr_yr}-{curr_yr+1}"

            no_apaar_students = []
            target_cls_low = target_class.strip().lower()
            target_cls_num = target_cls_low.replace('class', '').strip()

            for row in all_students:
                r_name = str(row.get('NAME', '')).strip()
                if not r_name or r_name.lower() in ['nan', 'none']:
                    continue

                if hasattr(self, '_is_student_active_in_session'):
                    if not self._is_student_active_in_session(row, curr_sess_str, tc_srs):
                        continue
                else:
                    r_sr_chk = str(row.get('SR NO', '')).strip().split('.')[0].lstrip('0') or '0'
                    st_stat = str(row.get('STUDENT STATUS', row.get('STATUS', ''))).strip().upper()
                    if r_sr_chk in tc_srs or any(k in st_stat for k in ['TC', 'LEFT', 'PASSOUT', 'PASSED OUT', 'INACTIVE']):
                        continue

                r_cls_raw = str(row.get('CLASS', '')).strip()
                r_cls_low = r_cls_raw.lower()
                r_cls_num = r_cls_low.replace('class', '').strip()

                if target_cls_low != 'all classes':
                    if r_cls_low != target_cls_low and r_cls_num != target_cls_num:
                        continue

                # APAAR ID की जाँच करें (12 अंक नहीं होने पर सूची में जोड़ें)
                raw_apr = str(row.get('APAAR ID', row.get('APAAR NO', ''))).strip()
                if raw_apr.endswith('.0'):
                    raw_apr = raw_apr[:-2]
                digits_apr = ''.join(filter(str.isdigit, raw_apr))

                if len(digits_apr) != 12:
                    no_apaar_students.append(row)

            if not no_apaar_students:
                self.popup('All Complete', f'Great! All active students in {target_class} have valid 12-digit APAAR IDs!')
                return

            def _sort_key(item):
                c_s = str(item.get('CLASS', '')).lower().replace('class', '').strip()
                c_n = int(c_s) if c_s.isdigit() else 99
                sr_s = str(item.get('SR NO', '')).split('.')[0].strip()
                sr_n = int(sr_s) if sr_s.isdigit() else 99999
                return (c_n, sr_n)

            no_apaar_students.sort(key=_sort_key)

            clean_cls_tag = target_class.replace(' ', '_')
            out_pdf = f"Students_Without_APAAR_ID_{clean_cls_tag}_{curr_sess_str.replace('-', '_')}.pdf"
            doc_pdf = SimpleDocTemplate(out_pdf, pagesize=A4, rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=18)
            story = []

            PURPLE_THEME = colors.HexColor("#4A148C")
            LIGHT_PURPLE = colors.HexColor("#F3E5F5")

            h_main = ParagraphStyle('H_M_AP', fontName='Helvetica-Bold', fontSize=14, leading=18, textColor=PURPLE_THEME, alignment=1)
            h_sub = ParagraphStyle('H_S_AP', fontName='Helvetica-Bold', fontSize=9.5, leading=13, textColor=colors.black, alignment=1)
            th_style = ParagraphStyle('T_H_AP', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.white, alignment=1)
            td_bold = ParagraphStyle('T_B_AP', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.black, alignment=1)
            td_left = ParagraphStyle('T_L_AP', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.black, alignment=0)
            td_norm = ParagraphStyle('T_N_AP', fontName='Helvetica', fontSize=7.5, leading=9.5, textColor=colors.black, alignment=1)

            story.append(Spacer(1, 6))
            story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_main))
            story.append(Paragraph(f"<b>LIST OF STUDENTS WITHOUT APAAR ID  •  {target_class.upper()}  •  SESSION: {curr_sess_str}</b>", h_sub))
            story.append(Spacer(1, 10))

            headers = [
                Paragraph("<b>S.No</b>", th_style),
                Paragraph("<b>SR NO</b>", th_style),
                Paragraph("<b>STUDENT NAME</b>", th_style),
                Paragraph("<b>FATHER'S NAME</b>", th_style),
                Paragraph("<b>MOTHER'S NAME</b>", th_style),
                Paragraph("<b>D.O.B.</b>", th_style),
                Paragraph("<b>CLASS</b>", th_style),
                Paragraph("<b>MOBILE NO</b>", th_style),
                Paragraph("<b>REMARK / SIGN</b>", th_style)
            ]
            table_rows = [headers]

            for idx, st in enumerate(no_apaar_students, start=1):
                def _val(k):
                    v = str(st.get(k, '')).strip()
                    if v.endswith('.0'):
                        v = v[:-2]
                    return '---' if v.lower() in ['', 'nan', 'none'] else v

                sr_v = _val('SR NO')
                nm_v = _val('NAME').upper()
                fn_v = _val("FATHER'S NAME").upper()
                mn_v = _val("MOTHER'S NAME").upper()
                cls_v = _val('CLASS').upper()

                dob_raw = _val('DATE OF BIRTH (DDMMYYYY)')
                if dob_raw == '---':
                    dob_raw = _val('DATE OF BIRTH')
                c_dt = dob_raw.replace('-', '').replace('/', '').strip()
                if len(c_dt) == 8 and c_dt.isdigit():
                    dob_v = f"{c_dt[0:2]}-{c_dt[2:4]}-{c_dt[4:8]}"
                elif len(c_dt) == 7 and c_dt.isdigit():
                    dob_v = f"0{c_dt[0]}-{c_dt[1:3]}-{c_dt[3:7]}"
                else:
                    dob_v = dob_raw

                mob_v = _val('MOBILE NUMBER')
                if mob_v == '---':
                    mob_v = _val('MOBILE NO')

                table_rows.append([
                    Paragraph(str(idx), td_bold),
                    Paragraph(sr_v, td_bold),
                    Paragraph(nm_v, td_left),
                    Paragraph(fn_v, td_norm),
                    Paragraph(mn_v, td_norm),
                    Paragraph(dob_v, td_norm),
                    Paragraph(cls_v, td_bold),
                    Paragraph(mob_v, td_norm),
                    Paragraph("APAAR Pending", td_norm)
                ])

            t_list = Table(table_rows, colWidths=[26, 38, 95, 92, 88, 54, 42, 60, 70], repeatRows=1)
            st_rules = [
                ('GRID', (0, 0), (-1, -1), 0.7, colors.HexColor("#4A4A4A")),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BACKGROUND', (0, 0), (-1, 0), PURPLE_THEME),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (2, 1), (2, -1), 'LEFT'),
                ('LEFTPADDING', (2, 1), (2, -1), 4),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4)
            ]
            for i in range(1, len(table_rows)):
                if i % 2 == 0:
                    st_rules.append(('BACKGROUND', (0, i), (-1, i), LIGHT_PURPLE))
            t_list.setStyle(TableStyle(st_rules))
            story.append(t_list)
            story.append(Spacer(1, 28))

            t_sig = Table(
                [
                    [Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)],
                    [Paragraph("CLASS TEACHER SIGNATURE", td_bold), Paragraph("HEADMASTER SEAL & SIGNATURE", td_bold)]
                ],
                colWidths=[282.5, 282.5]
            )
            t_sig.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
            story.append(t_sig)

            def draw_first_page_bg(canvas, document):
                canvas.saveState()
                if os.path.exists(get_exe_safe_path("basic.png")):
                    canvas.drawImage(get_exe_safe_path("basic.png"), 18, 786, width=42, height=40, mask='auto')
                logo_p = get_exe_safe_path("logo.png")
                if os.path.exists(logo_p):
                    canvas.drawImage(logo_p, 535, 786, width=42, height=40, mask='auto')
                    canvas.saveState()
                    canvas.setFillAlpha(0.04)
                    canvas.drawImage(logo_p, 172, 296, width=250, height=250, mask='auto')
                    canvas.restoreState()
                canvas.restoreState()

            def draw_later_pages_bg(canvas, document):
                canvas.saveState()
                logo_p = get_exe_safe_path("logo.png")
                if os.path.exists(logo_p):
                    canvas.setFillAlpha(0.04)
                    canvas.drawImage(logo_p, 172, 296, width=250, height=250, mask='auto')
                canvas.restoreState()

            doc_pdf.build(story, onFirstPage=draw_first_page_bg, onLaterPages=draw_later_pages_bg)
            self.popup('Report Hub', f"Without APAAR ID Student List Generated!\nTotal Pending Students: {len(no_apaar_students)}\nSaved: {out_pdf}")
            open_file_cross_platform(out_pdf)
        except Exception as ex:
            self.popup('Print Error', f"PDF Compilation Failed: {str(ex)}")
    
    def generate_staff_form_pdf(self, instance):
        import os
        pass
        import platform
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        
        STAFF_PHOTO_DIR = 'staff_photos'
        teacher_name = self.staff_fields["TEACHER'S NAME"].text.strip()
        ehrms_id_val = self.staff_fields['EHRMS ID'].text.strip()
        
        if not teacher_name or teacher_name.lower() == "teacher":
            self.popup('System Alert', "Teacher's Name is blank! Kindly search or enter staff details first."); return
            
        try:
            pdf_filename = f"Staff_Profile_{teacher_name.replace(' ', '_')}.pdf"
            doc = SimpleDocTemplate(pdf_filename, pagesize=A4, rightMargin=15, leftMargin=15, topMargin=135, bottomMargin=15)
            story = []
            
            HEADER_MAROON = colors.HexColor("#8B0000") 
            OFFICIAL_BLUE = colors.HexColor("#0F4C81") 
            STRIP_GREY = colors.HexColor("#808080")    
            GRID_LINE = colors.HexColor("#595959")     
            
            cell_bold = ParagraphStyle('C_B', fontName=MY_PROJECT_FONT, fontSize=10, leading=13, textColor=colors.black)
            cell_norm = ParagraphStyle('C_N', fontName=MY_PROJECT_FONT, fontSize=10, leading=13, textColor=colors.black)
            strip_style = ParagraphStyle('Str_Txt', fontName=MY_PROJECT_FONT, fontSize=11, leading=13, textColor=colors.white, alignment=1)
            
            # --- SECTION 1: OFFICIAL USE STRIP ---
            s1_data = [[Paragraph("<b>OFFICIAL EHRMS RECORD PANEL</b>", strip_style)]]
            t_s1 = Table(s1_data, colWidths=565, rowHeights=20)
            t_s1.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), STRIP_GREY), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
            story.append(t_s1)
            story.append(Spacer(1, 6))
            
            def f_txt(kw):
                if kw in self.staff_fields: return self.staff_fields[kw].text.strip()
                return ""

            office_grid = [
                [Paragraph("<b>S NO</b>", cell_bold), Paragraph(f_txt('S NO'), cell_norm),
                 Paragraph("<b>EHRMS ID</b>", cell_bold), Paragraph(ehrms_id_val, cell_bold)],
                [Paragraph("<b>DESIGNATION</b>", cell_bold), Paragraph(f_txt('DESIGNATION'), cell_bold),
                 Paragraph("<b>MOBILE NUMBER</b>", cell_bold), Paragraph(f_txt('MOBILE NUMBER'), cell_norm)]
            ]
            t_office = Table(office_grid, colWidths=(100, 182.5, 100, 182.5), rowHeights=(26, 26))
            t_office.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 1, GRID_LINE), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('BACKGROUND', (0,0), (0,-1), colors.HexColor("#F2F2F2")), ('BACKGROUND', (2,0), (2,-1), colors.HexColor("#F2F2F2")),
                ('LEFTPADDING', (0,0), (-1,-1), 6)
            ]))
            story.append(t_office)
            story.append(Spacer(1, 6))
            
            # --- SECTION 2: STAFF PERSONAL DETAIL STRIP ---
            s2_data = [[Paragraph("<b>STAFF PERSONAL AND JOINING DETAILS</b>", strip_style)]]
            t_s2 = Table(s2_data, colWidths=565, rowHeights=20)
            t_s2.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), STRIP_GREY), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
            story.append(t_s2)
            story.append(Spacer(1, 6))
            
            # 📸 ✨ [फ़ोटो पाथ डिटेक्टर हुक]: स्टोरी टेबल के अंदर इमेज डालने के लिए पाथ निकालना
            photo_file_path = ""
            if ehrms_id_val:
                clean_id = ehrms_id_val.replace('.0', '').strip()
                for ext in ('.jpg', '.png', '.jpeg', '.bmp'):
                    p_path = os.path.join(STAFF_PHOTO_DIR, f"{clean_id}{ext}")
                    if os.path.exists(p_path):
                        photo_file_path = p_path; break
                        
            if not photo_file_path or not os.path.exists(photo_file_path):
                if hasattr(self, 'selected_staff_photo_path') and self.selected_staff_photo_path and os.path.exists(str(self.selected_staff_photo_path).strip()):
                    photo_file_path = str(self.selected_staff_photo_path).strip()
            
            # अंतरराष्ट्रीय पासपोर्ट आकार (35mm × 45mm = ~99pt × ~127pt) विजेट बनाना
            if photo_file_path and os.path.exists(photo_file_path):
                staff_img_widget = Image(photo_file_path, width=35*mm, height=45*mm)
            else:
                staff_img_widget = Paragraph("<font size=8 color='#666655'><b>PASSPORT<br/>PHOTO</b></font>", cell_bold)

            # ✨ [मास्टर अलाइनमेंट फिक्स]: तीसरे कॉलम की रो नंबर 1 पर फ़ोटो विजेट लॉक कर दिया, बाकी रोज़ खाली रहेंगी
            staff_left_fields = [
                [Paragraph("<b>TEACHER'S NAME</b>", cell_bold), Paragraph(teacher_name.upper(), cell_bold), staff_img_widget],
                [Paragraph("<b>FATHER/HUSBAND'S NAME</b>", cell_bold), Paragraph(f_txt("FATHER/HUSBAND'S NAME").upper(), cell_norm), ""],
                [Paragraph("<b>MOTHER'S NAME</b>", cell_bold), Paragraph(f_txt("MOTHER'S NAME").upper(), cell_norm), ""],
                [Paragraph("<b>GENDER (MALE/FEMALE)</b>", cell_bold), Paragraph(f_txt('GENDER (MALE/FEMALE)'), cell_norm), ""],
                [Paragraph("<b>DATE OF BIRTH</b>", cell_bold), Paragraph(f_txt('DATE OF BIRTH'), cell_bold), ""],
                [Paragraph("<b>DATE OF BIRTH (IN WORDS)</b>", cell_bold), Paragraph(f_txt('DATE OF BIRTH (IN WORDS)').upper(), cell_norm), ""],
                [Paragraph("<b>AADHAR NUMBER</b>", cell_bold), Paragraph(f_txt('AADHAR NUMBER'), cell_norm), ""],
                [Paragraph("<b>EMAIL ID</b>", cell_bold), Paragraph(f_txt('EMAIL ID').lower(), cell_norm), ""],
                [Paragraph("<b>QUALIFICATION</b>", cell_bold), Paragraph(f_txt('QUALIFICATION').upper(), cell_norm), ""],
                [Paragraph("<b>FIRST JOINING DATE</b>", cell_bold), Paragraph(f_txt('FIRST JOINING DATE'), cell_norm), ""],
                [Paragraph("<b>CURRENT SCHOOL JOINING</b>", cell_bold), Paragraph(f_txt('CURRENT SCHOOL JOINING DATE'), cell_norm), ""],
                [Paragraph("<b>ADDRESS</b>", cell_bold), Paragraph(f_txt('ADDRESS').upper(), cell_norm), ""]
            ]
            
            t_st_left = Table(staff_left_fields, colWidths=(165, 250, 150), rowHeights=(28,28,28,28,28,28,28,28,28,28,28,28))
            t_st_left.setStyle(TableStyle([
                # ग्रिड लाइन्स को सिर्फ पहले दो कॉलम (0 और 1) तक ही सीमित रखा, तीसरे कॉलम (फोटो एरिया) में ग्रिड लाइन बंद!
                ('GRID', (0,0), (1,-1), 1, GRID_LINE), 
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('BACKGROUND', (0,0), (0,-1), colors.HexColor("#F9F9F9")), 
                ('LEFTPADDING', (0,0), (-1,-1), 6),
                
                # 🛡️ तीसरे कॉलम (फोटो एरिया) को पूरी तरह से एक बड़ा ब्लैंक बॉक्स (Span) बनाकर साफ़ करना
                ('SPAN', (2,0), (2,-1)), 
                ('ALIGN', (2,0), (2,-1), 'CENTER'),
                ('VALIGN', (2,0), (2,-1), 'MIDDLE'),
                ('BACKGROUND', (2,0), (2,-1), colors.white),
                ('BOX', (2,0), (2,-1), 1.2, colors.black), # फोटो के चारों तरफ एक साफ़ आउटलाइन बॉक्स
            ]))
            
            st_block = [[t_st_left, Spacer(1, 1)]]
            t_st_main = Table(st_block, colWidths=(565, 0))
            t_st_main.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'TOP'), ('LEFTPADDING', (0,0), (-1,-1), 0), ('RIGHTPADDING', (0,0), (-1,-1), 0),
                ('TOPPADDING', (0,0), (-1,-1), 0), ('BOTTOMPADDING', (0,0), (-1,-1), 0)
            ]))
            story.append(t_st_main)
            story.append(Spacer(1, 95))
            
            # --- SIGNATURE BLOCK ---
            sig_right_style = ParagraphStyle('S_R', fontName='Helvetica-Bold', fontSize=10, leading=13, textColor=colors.black, alignment=2)
            sig_data = [
                [Paragraph("<b>________________________<br/><br/>Teacher's Signature</b>", cell_bold),
                 Paragraph("<b>________________________<br/><br/>Headmaster Signature</b>", sig_right_style)]
            ]
            t_sig = Table(sig_data, colWidths=(282.5, 282.5))
            t_sig.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'BOTTOM'), ('LEFTPADDING', (0,0), (-1,-1), 0), ('RIGHTPADDING', (0,0), (-1,-1), 0)
            ]))
            story.append(t_sig)
            
            # --- CANVAS DECORATIONS (BORDERS, LOGOS, WATERMARK) ---
            def draw_staff_canvas_decorations(canvas, document):
                canvas.saveState()
                canvas.setStrokeColor(HEADER_MAROON); canvas.setLineWidth(2); canvas.rect(8, 8, 579, 826) 
                canvas.setStrokeColor(OFFICIAL_BLUE); canvas.setLineWidth(0.8); canvas.rect(11, 11, 573, 820)
                
                if os.path.exists(get_exe_safe_path("basic.png")):
                    try: canvas.drawImage(get_exe_safe_path("basic.png"), 20, 756, width=46, height=46, mask='auto')
                    except: pass
                    
                if os.path.exists(get_exe_safe_path("logo.png")):
                    try: canvas.drawImage(get_exe_safe_path("logo.png"), 528, 756, width=46, height=46, mask='auto')
                    except: pass

                canvas.setFillColor(HEADER_MAROON); canvas.setFont("Helvetica-Bold", 12)
                canvas.drawCentredString(297, 792, "UTTAR PRADESH BASIC SHIKSHA PARISHAD, PRAYAGRAJ")
                
                canvas.setFillColor(OFFICIAL_BLUE); canvas.setFont("Helvetica-Bold", 16)
                canvas.drawCentredString(297, 773, "PRIMARY SCHOOL PANAUTA")
                canvas.setFillColor(colors.black)
                canvas.setFont(MY_PROJECT_FONT, 12)
                canvas.drawCentredString(297, 760, "BLOCK - WAZIRGANJ, DISTRICT - BUDAUN, 243601")
                
                canvas.setFillColor(OFFICIAL_BLUE)
                canvas.setFont("Helvetica-Bold", 11)
                canvas.drawCentredString(297, 742, "STAFF BIODATA FORM")
                canvas.setFillColor(colors.black)
                canvas.setFont("Helvetica-Bold", 9)
                canvas.drawCentredString(297, 729, "SESSION - 2026-2027")

                if os.path.exists(get_exe_safe_path("logo.png")):
                    try:
                        canvas.saveState()
                        canvas.setFillAlpha(0.06) 
                        canvas.drawImage(get_exe_safe_path("logo.png"), 172, 296, width=250, height=250, mask='auto')
                        canvas.restoreState()
                    except:
                        pass
                canvas.restoreState()
                
            doc.build(story, onFirstPage=draw_staff_canvas_decorations)
            self.popup('Print Engine', f"STAFF BIODATA FORM IS READY!\nSAVED: {pdf_filename}")
            open_file_cross_platform(pdf_filename)
        except Exception as e:
            self.popup('Print Error', f"ReportLab Interruption: {str(e)}")
   
    # 🖨️ 🏛️ [ALL STAFF CONSOLIDATED REGISTER PDF WITH 15mm x 20mm PHOTO]
    def generate_all_staff_register_pdf(self, instance):
        import os
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer, Image
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors

        stf_file = 'Staff_Database.xlsx'
        if not os.path.exists(stf_file):
            self.popup('Alert', 'Staff Database is empty! Please save staff details first.')
            return

        try:
            df = pd.read_excel(stf_file, dtype=str)
            staff_rows = [dict(r) for _, r in df.iterrows() if str(r.get("TEACHER'S NAME", '')).strip().lower() not in ['', 'nan', 'none']]
            if not staff_rows:
                self.popup('No Data', 'No staff records found in database.')
                return

            out_pdf = "All_Staff_Consolidated_Register_2026_2027.pdf"
            doc_pdf = SimpleDocTemplate(out_pdf, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=18)
            story = []

            NAVY_THEME = colors.HexColor("#0A3663")
            LIGHT_BLUE = colors.HexColor("#F2F7FB")
            h_main = ParagraphStyle('H_M_STF', fontName='Helvetica-Bold', fontSize=17, leading=21, textColor=NAVY_THEME, alignment=1)
            h_sub = ParagraphStyle('H_S_STF', fontName='Helvetica-Bold', fontSize=10, leading=13, textColor=colors.black, alignment=1)
            th_style = ParagraphStyle('T_H_STF', fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=colors.white, alignment=1)
            td_bold = ParagraphStyle('T_B_STF', fontName='Helvetica-Bold', fontSize=8, leading=10.5, textColor=colors.black, alignment=1)
            td_norm = ParagraphStyle('T_N_STF', fontName='Helvetica', fontSize=8, leading=10.5, textColor=colors.black, alignment=1)

            story.append(Spacer(1, 8))
            story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_main))
            story.append(Paragraph("<b>CONSOLIDATED SCHOOL STAFF REGISTER (SESSION: 2026-2027)</b>", h_sub))
            story.append(Spacer(1, 12))

            headers = [
                Paragraph("<b>S.No</b>", th_style),
                Paragraph("<b>EHRMS ID</b>", th_style),
                Paragraph("<b>TEACHER'S NAME</b>", th_style),
                Paragraph("<b>DESIGNATION</b>", th_style),
                Paragraph("<b>FATHER / HUSBAND</b>", th_style),
                Paragraph("<b>D.O.B.</b>", th_style),
                Paragraph("<b>QUALIFICATION</b>", th_style),
                Paragraph("<b>JOINING DATE</b>", th_style),
                Paragraph("<b>AADHAAR NO.</b>", th_style),
                Paragraph("<b>MOBILE NO.</b>", th_style),
                Paragraph("<b>PHOTO</b>", th_style)
            ]
            table_data = [headers]

            for idx, r in enumerate(staff_rows, start=1):
                def _c(k):
                    v = str(r.get(k, '')).strip()
                    if v.endswith('.0'): v = v[:-2]
                    return '---' if v.lower() in ['', 'nan', 'none'] else v

                e_id = _c('EHRMS ID')
                p_pth = ""
                for folder in [STAFF_PHOTO_DIR, 'staff_photos']:
                    for ext in ['.jpg', '.jpeg', '.png', '.bmp']:
                        p_try = os.path.join(folder, f"{e_id}{ext}")
                        if os.path.exists(p_try):
                            p_pth = p_try; break
                    if p_pth: break
                if not p_pth and os.path.exists(str(r.get('PHOTO_PATH', '')).strip()):
                    p_pth = str(r.get('PHOTO_PATH', '')).strip()

                if p_pth and os.path.exists(p_pth):
                    try:
                        img_w = Image(p_pth, width=15*mm, height=20*mm)
                    except Exception:
                        img_w = Paragraph("<i>No Pic</i>", td_norm)
                else:
                    img_w = Paragraph("<i>No Pic</i>", td_norm)

                table_data.append([
                    Paragraph(str(idx), td_bold),
                    Paragraph(e_id, td_bold),
                    Paragraph(_c("TEACHER'S NAME").upper(), td_bold),
                    Paragraph(_c('DESIGNATION').upper(), td_norm),
                    Paragraph(_c("FATHER/HUSBAND'S NAME").upper(), td_norm),
                    Paragraph(_c('DATE OF BIRTH'), td_norm),
                    Paragraph(_c('QUALIFICATION').upper(), td_norm),
                    Paragraph(_c('CURRENT SCHOOL JOINING DATE'), td_norm),
                    Paragraph(_c('AADHAR NUMBER'), td_norm),
                    Paragraph(_c('MOBILE NUMBER'), td_norm),
                    img_w
                ])

            t_all = Table(table_data, colWidths=[28, 62, 105, 85, 100, 62, 68, 65, 85, 77, 65], repeatRows=1)
            st_rules = [
                ('GRID', (0, 0), (-1, -1), 0.8, colors.HexColor("#4A4A4A")),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BACKGROUND', (0, 0), (-1, 0), NAVY_THEME),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4)
            ]
            for i in range(1, len(table_data)):
                if i % 2 == 0:
                    st_rules.append(('BACKGROUND', (0, i), (-1, i), LIGHT_BLUE))
            t_all.setStyle(TableStyle(st_rules))
            story.append(t_all)
            story.append(Spacer(1, 25))

            t_sig = Table([[Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)],
                           [Paragraph("VERIFIED BY", td_bold), Paragraph("HEADMASTER SEAL & SIGNATURE", td_bold)]], colWidths=[400, 402])
            t_sig.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
            story.append(t_sig)

            def draw_all_stf_bg(canvas, document):
                canvas.saveState()
                if os.path.exists(get_exe_safe_path("basic.png")):
                    canvas.drawImage(get_exe_safe_path("basic.png"), 20, 535, width=48, height=46, mask='auto')
                logo_p = get_exe_safe_path("logo.png")
                if os.path.exists(logo_p):
                    canvas.drawImage(logo_p, 770, 535, width=48, height=46, mask='auto')
                    canvas.saveState(); canvas.setFillAlpha(0.04); canvas.drawImage(logo_p, 296, 150, width=250, height=250, mask='auto'); canvas.restoreState()
                canvas.restoreState()

            doc_pdf.build(story, onFirstPage=draw_all_stf_bg)
            self.popup('Report Hub', f"All Staff Consolidated Register PDF Generated!\nSaved: {out_pdf}")
            open_file_cross_platform(out_pdf)
        except Exception as ex:
            self.popup('Print Error', f"PDF Compilation Failed: {str(ex)}")

    def generate_student_report_card_pdf(self, instance):
        import os
        pass
        import platform
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.platypus import Image as RLImage
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        
        # --- 🔤 [ग्लोबल हिंदी-इंग्लिश फॉन्ट सिंक] ---
        HINDI_FONT_NAME = MY_PROJECT_FONT

        st_profile = getattr(self, 'current_report_student_profile', {})
        compiled_marks = getattr(self, 'student_marks_summary', {})
        
        st_name = st_profile.get('NAME', '')
        sr_no_val = st_profile.get('SR NO', '')
        class_val = str(st_profile.get('CLASS', '')).strip()
        
        if not st_name:
            self.popup('System Alert', "Student details could not be loaded!"); return
            
        try:
            pdf_filename = f"Report_Card_SR_{sr_no_val.replace(' ', '_')}.pdf"
            doc = SimpleDocTemplate(pdf_filename, pagesize=A4, rightMargin=15, leftMargin=15, topMargin=112, bottomMargin=15)
            story = []
            
            PURPLE_THEME = colors.HexColor("#3F2583")  
            LIGHT_PURPLE = colors.HexColor("#F1EEF9")  
            BORDER_GOLD = colors.HexColor("#D4AF37")   
            GRID_LINE = colors.HexColor("#595959")     
            
            styles = getSampleStyleSheet()
            cell_bold = ParagraphStyle('C_B', fontName=HINDI_FONT_NAME, fontSize=10, leading=13, textColor=colors.black)
            cell_norm = ParagraphStyle('C_N', fontName=HINDI_FONT_NAME, fontSize=10, leading=13, textColor=colors.black)
            
            center_bold = ParagraphStyle('C_Bold', fontName='Helvetica-Bold', fontSize=10, leading=13, textColor=colors.black, alignment=1)
            center_norm = ParagraphStyle('C_Norm', fontName='Helvetica', fontSize=10, leading=13, textColor=colors.black, alignment=1)
            
            table_header_style = ParagraphStyle('T_H', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=colors.white, alignment=1)
            strip_style = ParagraphStyle('Str_Txt', fontName='Helvetica-Bold', fontSize=12, leading=14, textColor=colors.white, alignment=1)
            sub_strip_style = ParagraphStyle('SubStr', fontName=HINDI_FONT_NAME, fontSize=10, leading=13, textColor=colors.white, alignment=1)
            
            # --- 🗂️ SECTION 1: REPORT CARD BANNER ---
            banner_width_val = 565
            banner_width_total = [banner_width_val]
            banner_data = [
                [Paragraph("<b>REPORT CARD</b>", strip_style)],
                [Paragraph("Academic Session  •  2025-2026", sub_strip_style)]
            ]
            t_banner = Table(banner_data, colWidths=banner_width_total, rowHeights=20)
            t_banner.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), PURPLE_THEME),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('BOTTOMPADDING', (0,0), (-1,-1), 2), ('TOPPADDING', (0,0), (-1,-1), 2)
            ]))
            story.append(t_banner)
            story.append(Spacer(1, 6))
            
            # --- 📸 SECTION 2: STUDENT PROFILE GRID WITH PASSPORT PHOTO ---
            photo_file_path = ""
            if sr_no_val:
                clean_id = sr_no_val.replace('.0', '').strip()
                for ext in ['.jpg', '.png', '.jpeg', '.bmp']:
                    p_path = os.path.join('student_photos', f"{clean_id}{ext}")
                    if os.path.exists(p_path):
                        photo_file_path = p_path; break
                        
            if not photo_file_path or not os.path.exists(photo_file_path):
                if hasattr(self, 'selected_photo_path') and self.selected_photo_path and os.path.exists(str(self.selected_photo_path).strip()):
                    photo_file_path = str(self.selected_photo_path).strip()
            
            if photo_file_path and os.path.exists(photo_file_path):
                try: student_img_widget = RLImage(photo_file_path, width=35*mm, height=40*mm)
                except: student_img_widget = Paragraph("<font size=8 color='#777777'><b>PHOTO ERROR</b></font>", cell_bold)
            else:
                student_img_widget = Paragraph("<font size=8 color='#777777'><b>PASSPORT<br/>PHOTO</b></font>", cell_bold)

            w_label_1 = 95
            w_value_1 = 130
            w_label_2 = 95
            w_value_2 = 145
            w_photo_column = 100
            profile_column_widths_list = [w_label_1, w_value_1, w_label_2, w_value_2, w_photo_column]
            profile_row_heights_list = [22.5, 22.5, 22.5, 22.5, 22.5]

            raw_dob = st_profile.get('DATE OF BIRTH', '---')
            dob_words = date_to_words_eng(raw_dob) if raw_dob != '---' else '---'
            # ✨ [सुधार फिक्स 1]: नंबर और शब्दों को आपस में कंबाइन किया गया
            full_dob_combined = f"{raw_dob} &nbsp;({dob_words.upper()})" if raw_dob != '---' else '---'

            # ✨ [सुधार फिक्स 2]: सभी फील्ड्स के आगे विसर्ग (:) लगा दिया गया है
            profile_grid = [
                [Paragraph("Student Name :", cell_norm), Paragraph(f"<b>{st_name.upper()}</b>", cell_bold),
                 Paragraph("Class :", cell_norm), Paragraph(class_val if class_val else "Class 1", cell_bold), student_img_widget],
                [Paragraph("Admission No :", cell_norm), Paragraph(sr_no_val, cell_bold),
                 Paragraph("Session :", cell_norm), Paragraph("2025-2026", cell_norm), ""],
                [Paragraph("Father's Name :", cell_norm), Paragraph(st_profile.get("FATHER'S NAME", '').upper(), cell_norm),
                 Paragraph("Mother's Name :", cell_norm), Paragraph(st_profile.get("MOTHER'S NAME", '').upper(), cell_norm), ""],
                [Paragraph("Date of Birth :", cell_norm), Paragraph(f"<font size=8.5><b>{full_dob_combined}</b></font>", cell_bold), "", "", ""],
                [Paragraph("PEN No :", cell_norm), Paragraph(st_profile.get('PEN NO', '---'), cell_norm),
                 Paragraph("APAAR ID :", cell_norm), Paragraph(st_profile.get('APAAR ID', '---'), cell_norm), ""]
            ]
            
            t_profile = Table(profile_grid, colWidths=profile_column_widths_list, rowHeights=profile_row_heights_list)
            t_profile.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('LINEBELOW', (0,0), (3,4), 0.5, colors.HexColor("#D3D3D3")),
                ('SPAN', (4,0), (4,4)), 
                ('SPAN', (1,3), (3,3)), # कंबाइन DOB को पूरे ३ खानों तक क्षैतिज मर्ज किया
                ('ALIGN', (4,0), (4,4), 'CENTER'),
                ('VALIGN', (4,0), (4,4), 'MIDDLE'),
                ('BOX', (4,0), (4,4), 1.2, PURPLE_THEME), 
                ('TOPPADDING', (0,0), (-1,-1), 1), ('BOTTOMPADDING', (0,0), (-1,-1), 1)
            ]))
            story.append(t_profile)
            story.append(Spacer(1, 10))
            
            # --- 📊 SECTION 3: STATEMENT OF MARKS ---
            story.append(Paragraph("<font color='#3F2583'><b>STATEMENT OF MARKS</b></font>", ParagraphStyle('SecT', fontName='Helvetica-Bold', fontSize=10.5, leading=13)))
            story.append(Spacer(1, 4))
            
            is_class_1_or_2 = any(x in class_val.lower() for x in ['1', '2', 'one', 'two'])
            subjects_list = ["HINDI", "ENGLISH", "MATHS"] if is_class_1_or_2 else ["HINDI", "ENGLISH", "SANSKRIT", "MATHS", "HAMARA PARIVESH", "ART", "PHYSICAL EDUCATION", "ENVIRONMENT", "WORK EXPERIENCE", "NAITIK SHIKSHA"]
            max_subjects = len(subjects_list)

            # ✨ [क्रिटिकल फिक्स]: फ़ंक्शन को लूप से ठीक पहले डिक्लेअर किया गया ताकि अनफाइंड एरर जड़ से ख़त्म हो जाए
            def calculate_grade(score):
                if score >= 91: return 'A'
                elif score >= 76: return 'B'
                elif score >= 56: return 'C'
                elif score >= 41: return 'D'
                return 'E'

            total_st1, total_st2, total_half, total_annual, total_grand = 0, 0, 0, 0, 0
            valid_subject_count = 0 
            
            w_col_idx = 25
            w_col_sub = 270
            w_col_mark = 54
            master_marks_table_widths = [w_col_idx, w_col_sub, w_col_mark, w_col_mark, w_col_mark, w_col_mark, w_col_mark]
            
            marks_rows = [
                [
                    Paragraph("<b>#</b>", table_header_style), Paragraph("<b>SUBJECT</b>", table_header_style),
                    Paragraph("<b>ST1</b>", table_header_style), Paragraph("<b>HALF</b>", table_header_style),
                    Paragraph("<b>ST2</b>", table_header_style), Paragraph("<b>ANNUAL</b>", table_header_style),
                    Paragraph("<b>TOTAL</b>", table_header_style)
                ],
                [
                    Paragraph("", table_header_style), Paragraph("", table_header_style),
                    Paragraph("<b>(10)</b>", table_header_style), Paragraph("<b>YEARLY (30)</b>", table_header_style),
                    Paragraph("<b>(10)</b>", table_header_style), Paragraph("<b>(50)</b>", table_header_style),
                    Paragraph("<b>(100)</b>", table_header_style)
                ]
            ]
            
            for idx, sub in enumerate(subjects_list, start=1):
                st1 = compiled_marks.get(f"{sub}_ST1", 0)
                half = compiled_marks.get(f"{sub}_HALF", 0)
                st2 = compiled_marks.get(f"{sub}_ST2", 0)
                annual = compiled_marks.get(f"{sub}_ANNUAL", 0)
                sub_total = st1 + half + st2 + annual
                
                if sub_total > 0:
                    valid_subject_count += 1
                    total_st1 += st1; total_st2 += st2; total_half += half; total_annual += annual; total_grand += sub_total
                    temp_row = [
                        Paragraph(str(idx), center_norm), Paragraph(f"<b>{sub}</b>", cell_bold),
                        Paragraph(str(st1), center_norm), Paragraph(str(half), center_norm),
                        Paragraph(str(st2), center_norm), Paragraph(str(annual), center_norm),
                        Paragraph(f"<b>{sub_total}</b>", center_bold)
                    ]
                else:
                    temp_row = [Paragraph(str(idx), center_norm), Paragraph(sub, cell_norm), Paragraph("-", center_norm), Paragraph("-", center_norm), Paragraph("-", center_norm), Paragraph("-", center_norm), Paragraph("-", center_norm)]
                marks_rows.append(temp_row)
                
            if valid_subject_count == 0: valid_subject_count = max_subjects

            marks_rows.append([
                Paragraph("", center_norm), Paragraph("<b>Grand Total</b>", cell_bold),
                Paragraph(f"<b>{total_st1}</b>", center_bold), Paragraph(f"<b>{total_half}</b>", center_bold),
                Paragraph(f"<b>{total_st2}</b>", center_bold), Paragraph(f"<b>{total_annual}</b>", center_bold),
                Paragraph(f"<font color='#3F2583'><b>{total_grand} / {valid_subject_count*100}</b></font>", center_bold)
            ])

            t_matrix = Table(marks_rows, colWidths=master_marks_table_widths)
            t_style = [
                ('GRID', (0,0), (-1,-1), 0.8, GRID_LINE),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('BACKGROUND', (0,0), (-1,1), PURPLE_THEME), 
                ('SPAN', (0,0), (0,1)), 
                ('SPAN', (1,0), (1,1)), 
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('BACKGROUND', (0,-1), (-1,-1), LIGHT_PURPLE),
                ('TOPPADDING', (0,0), (-1,-1), 4), ('BOTTOMPADDING', (0,0), (-1,-1), 4)
            ]
            
            for i in range(2, max_subjects + 2):
                if i % 2 == 1: 
                    t_style.append(('BACKGROUND', (0, i), (-1, i), colors.HexColor("#F7F5FB")))
                else:
                    t_style.append(('BACKGROUND', (0, i), (-1, i), colors.white))
                    
            t_matrix.setStyle(TableStyle(t_style))
            story.append(t_matrix)
            story.append(Spacer(1, 10))
            
            # --- 📈 SECTION 4: PROGRESS BOXES ---
            perc_val = (total_grand / (valid_subject_count * 100)) * 100 if total_grand > 0 else 0
            final_grade = calculate_grade(perc_val) if total_grand > 0 else "-"
            
            box_style_title = ParagraphStyle('BT', fontName='Helvetica', fontSize=8, leading=11, textColor=colors.HexColor("#333333"), alignment=1)
            box_style_score = ParagraphStyle('BS', fontName='Helvetica-Bold', fontSize=13, leading=16, textColor=PURPLE_THEME, alignment=1)
            
            cards_grid = [
                [Paragraph("TOTAL MARKS", box_style_title), Paragraph("PERCENTAGE", box_style_title), Paragraph("OVERALL GRADE", box_style_title), Paragraph("CLASS RANK", box_style_title), Paragraph("RESULT STATUS", box_style_title)],
                [Paragraph(f"<b>{total_grand} / {valid_subject_count*100}</b>", box_style_score), Paragraph(f"<b>{perc_val:.1f}%</b>", box_style_score), Paragraph(f"<b>{final_grade}</b>", box_style_score), Paragraph("<b>#1</b>", box_style_score), Paragraph("<b>PASS</b>" if perc_val >= 40 else "<b>---</b>", box_style_score)]
            ]
            
            w_card_single = 113
            cards_columns_widths_list = [w_card_single, w_card_single, w_card_single, w_card_single, w_card_single]
            
            t_cards = Table(cards_grid, colWidths=cards_columns_widths_list)
            t_cards.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 1, PURPLE_THEME),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('BACKGROUND', (0,0), (-1,0), LIGHT_PURPLE),
                ('TOPPADDING', (0,0), (-1,-1), 5), ('BOTTOMPADDING', (0,0), (-1,-1), 5),
                ('BACKGROUND', (4,1), (4,1), colors.HexColor("#2E7D32")) if perc_val >= 40 else ('BACKGROUND', (4,1), (4,1), colors.white),
                ('TEXTCOLOR', (4,1), (4,1), colors.white) if perc_val >= 40 else ('TEXTCOLOR', (4,1), (4,1), colors.black)
            ]))
            story.append(t_cards)
            story.append(Spacer(1, 10))
            
                       # --- 📝 SECTION 5: GRADE SCALE PANEL ---
            scale_style = ParagraphStyle('GS', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=colors.black, alignment=1)
            g_scale_data = [[Paragraph("GRADE SCALE : &nbsp;&nbsp;&nbsp;&nbsp; A (100%-91%) &nbsp;&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;&nbsp; B (90%-76%) &nbsp;&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;&nbsp; C (75%-56%) &nbsp;&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;&nbsp; D (55%-41%) &nbsp;&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;&nbsp; E (Below 40% Fail)", scale_style)]]
            
            t_g_box = Table(g_scale_data, colWidths=banner_width_total, rowHeights=20)
            t_g_box.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), LIGHT_PURPLE), 
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), 
                ('GRID', (0,0), (-1,-1), 1, PURPLE_THEME)
            ]))
            story.append(t_g_box)
            
            # --- 🎨 MASTER CANVAS DECORATIONS ---
            def draw_premium_canvas_decorations(canvas, document):
                canvas.saveState()
                
                canvas.setStrokeColor(PURPLE_THEME); canvas.setLineWidth(1.5); canvas.rect(8, 8, 579, 826) 
                canvas.setStrokeColor(BORDER_GOLD); canvas.setLineWidth(0.6); canvas.rect(10, 10, 575, 822)
                
                if os.path.exists(get_exe_safe_path("basic.png")):
                    try: canvas.drawImage(get_exe_safe_path("basic.png"), 18, 742, width=55, height=55, mask='auto')
                    except: pass
                if os.path.exists(get_exe_safe_path("logo.png")):
                    try: canvas.drawImage(get_exe_safe_path("logo.png"), 522, 742, width=55, height=55, mask='auto')
                    except: pass

                canvas.setFillColor(PURPLE_THEME); canvas.setFont("Helvetica-Bold", 22)
                canvas.drawCentredString(297, 778, "PRIMARY SCHOOL PANAUTA")
                
                canvas.setFillColor(colors.black); canvas.setFont("Helvetica-Bold", 10.5)
                canvas.drawCentredString(297, 762, "BLOCK - WAZIRGANJ, DISTRICT - BUDAUN, UDISE - 09191204201")
                
                canvas.setFillColor(colors.black); canvas.setFont("Helvetica-Bold", 9.5)
                canvas.drawCentredString(297, 748, "Phone: 9458500800  |  Email: pspanauta1@gmail.com")

                if os.path.exists(get_exe_safe_path("logo.png")):
                    try:
                        canvas.saveState()
                        canvas.setFillAlpha(0.06) 
                        canvas.drawImage(get_exe_safe_path("logo.png"), 172, 260, width=250, height=250, mask='auto')
                        canvas.restoreState()
                    except: pass
                    
                sig_y_pos = 38
                canvas.setStrokeColor(colors.black); canvas.setLineWidth(1)
                
                canvas.line(30, sig_y_pos + 15, 180, sig_y_pos + 15)
                canvas.line(222, sig_y_pos + 15, 372, sig_y_pos + 15)
                canvas.line(415, sig_y_pos + 15, 565, sig_y_pos + 15)
                
                canvas.setFillColor(colors.black); canvas.setFont("Helvetica-Bold", 9.5)
                canvas.drawCentredString(105, sig_y_pos, "CLASS TEACHER")
                canvas.drawCentredString(297, sig_y_pos, "EXAM CONTROLLER")
                canvas.drawCentredString(490, sig_y_pos, "PRINCIPAL")
                
                canvas.restoreState()
                
            doc.build(story, onFirstPage=draw_premium_canvas_decorations)
            self.popup('Report Hub', f"Report Card generated successfully!\nSaved as: {pdf_filename}")
            open_file_cross_platform(pdf_filename)
        except Exception as e:
            self.popup('Print Error', f"ReportLab Engine Interruption: {str(e)}")

    # 🖨️ 🍱 [भाग ए]: मासिक खाद्यान्न प्रोग्रेस रिपोर्ट (MPR) जनरेट करने का इंजन (Windows + Android क्रॉस-प्लेटफ़ॉर्म)
    def generate_mdm_monthly_mpr_pdf(self):
        import os
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors
        
        m_name = self.mdm_month_spinner.text.strip()
        y_name = self.mdm_year_spinner.text.strip()
        target_period = f"{m_name}-{y_name}".lower().strip()
        mdm_file = 'MDM_Database.xlsx'
        
        if not os.path.exists(mdm_file):
            self.popup('Alert', 'MDM Database is empty! Please save data first.'); return
            
        try:
            df_m = pd.read_excel(mdm_file, dtype=str)
            filtered_rows = []
            for _, r_m in df_m.iterrows():
                if str(r_m.get('Month-Year', '')).strip().lower() == target_period:
                    filtered_rows.append(dict(r_m))
            
            if not filtered_rows:
                self.popup('No Data', f'No food distribution data found for {m_name}-{y_name}'); return
                
            working_rows = []
            for r_w in filtered_rows:
                opt_s = str(r_w.get('MDM Opted', '')).strip().upper()
                if opt_s != 'HOLIDAY' and opt_s not in ['', '0', 'NAN']:
                    working_rows.append(r_w)

            total_working_days = len(working_rows)
            
            def get_safe_sum(column_name):
                s_val = 0
                for rw in working_rows:
                    try: s_val += int(float(str(rw.get(column_name, 0)).strip() or 0))
                    except Exception: pass
                return s_val
                
            total_mdm_served = get_safe_sum('MDM Opted')
            total_fruits_served = get_safe_sum('Fruit Distributed')
            total_suppl_served = get_safe_sum('Hand Wash')
            
            total_wheat_used = 0.0
            total_rice_used = 0.0
            for rw in working_rows:
                try: total_wheat_used += float(str(rw.get('Wheat_KG', 0)).strip() or 0)
                except Exception: pass
                try: total_rice_used += float(str(rw.get('Rice_KG', 0)).strip() or 0)
                except Exception: pass
            filtered_df = pd.DataFrame(filtered_rows)
            
            # ✨ [गुणा लागत गणना फ़ॉर्मूला इंजन Lock - Dynamic Rates]
            all_r = self._get_mdm_all_rates()
            calc_total_conv_cost = total_mdm_served * all_r['conv']
            calc_total_fruit_cost = total_fruits_served * all_r['fruit']
            calc_total_suppl_cost = sum(
                float(str(rw.get('Halwa Cost', 0)).strip() or 0) for rw in working_rows
            )
            if calc_total_suppl_cost == 0 and total_suppl_served > 0:
                calc_total_suppl_cost = total_suppl_served * all_r['meetha']

            out_pdf_name = f"MDM_Monthly_MPR_{m_name}_{y_name}.pdf"
            doc_pdf = SimpleDocTemplate(out_pdf_name, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=15)
            pdf_story = []
            
            BROWN_THEME = colors.HexColor("#7A3E00"); LIGHT_GOLD = colors.HexColor("#FFF8E7")
            h_main = ParagraphStyle('H_M_M', fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=BROWN_THEME, alignment=1)
            h_sub = ParagraphStyle('H_S_M', fontName='Helvetica-Bold', fontSize=10.5, leading=14, textColor=colors.black, alignment=1)
            th_style = ParagraphStyle('T_H_M', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.white, alignment=1)
            td_bold = ParagraphStyle('T_D_B_M', fontName='Helvetica-Bold', fontSize=8, leading=11, textColor=colors.black, alignment=1)
            td_norm = ParagraphStyle('T_D_N_M', fontName='Helvetica', fontSize=8, leading=11, textColor=colors.black, alignment=1)
            
            smry_title = ParagraphStyle('S_T_M', fontName='Helvetica-Bold', fontSize=9, leading=11, textColor=BROWN_THEME, alignment=1)
            smry_val = ParagraphStyle('S_V_M', fontName='Helvetica-Bold', fontSize=11, leading=13, textColor=colors.black, alignment=1)
            
            pdf_story.append(Spacer(1, 15))
            pdf_story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_main))
            pdf_story.append(Paragraph(f"<b>MID-DAY MEAL (MDM) MONTHLY PROGRESS REPORT (MPR)  •  PERIOD: {m_name.upper()} {y_name}</b>", h_sub))
            pdf_story.append(Spacer(1, 12))
            
                        # ✨ [क्रिटिकल फिक्स 1]: हेडर रो को शुद्ध स्ट्रिंग टेक्स्ट में बदला गया ताकि INNERGRID शत-प्रतिशत रेंडर हो सके!
            row_headers = ["TOTAL DAYS", "CONVERSION COST", "FRUITS COST", "SUPPLEMENT COST", "WHEAT REGISTER", "RICE REGISTER"]
            
            row_data_composite = [
                Paragraph(f"<b>{total_working_days} Days</b>", smry_val), 
                Paragraph(f"Fed: {total_mdm_served}<br/><font color='green'><b>Rs.{calc_total_conv_cost:.2f}</b></font>", smry_val), 
                Paragraph(f"Fed: {total_fruits_served}<br/><font color='green'><b>Rs.{calc_total_fruit_cost:.2f}</b></font>", smry_val), 
                Paragraph(f"Served: {total_suppl_served}<br/><font color='green'><b>Rs.{calc_total_suppl_cost:.2f}</b></font>", smry_val), 
                Paragraph(f"<b>{total_wheat_used:.2f} KG</b>", smry_val), 
                Paragraph(f"<b>{total_rice_used:.2f} KG</b>", smry_val)
            ]
            
            summary_table_data = [row_headers, row_data_composite]
            
            # 📐 [क्रिटिकल फिक्स 2]: निचली मुख्य तालिका की कुल चौड़ाई (36+46+73*9 = 812 पॉइंट्स) के एकदम बराबर आवंटन फिक्स
            w_box_unit = 812.0 / 6.0
            
            t_summary = Table(summary_table_data, colWidths=[w_box_unit]*6)
            
            # ✨ [क्रिटिकल फिक्स 3]: 'GRID' और 'BOX' दोनों को एक साथ लगाकर लाइनों को 100% कड़ाई से लॉक किया गया
            t_summary.setStyle(TableStyle([
                ('TEXTCOLOR', (0,0), (-1,0), BROWN_THEME),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE', (0,0), (-1,0), 10.5),
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#FAF0E6")), 
                ('BACKGROUND', (0,1), (-1,1), colors.HexColor("#FFFDE7")), 
                ('GRID', (0,0), (-1,-1), 1.2, BROWN_THEME), 
                ('BOX', (0,0), (-1,-1), 1.5, BROWN_THEME),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), 
                ('ALIGN', (0,0), (-1,-1), 'CENTER'), 
                ('TOPPADDING', (0,0), (-1,-1), 7), 
                ('BOTTOMPADDING', (0,0), (-1,-1), 7)
            ]))
            pdf_story.append(t_summary); pdf_story.append(Spacer(1, 15))

            # ✨ [सुधार 4]: पूरे महीने की सभी तारीखें (All Dates) क्रमानुसार स्वतः मैप करने का लूप इंजन
            reg_headers = [Paragraph("<b>DATE</b>", th_style), Paragraph("<b>DAY</b>", th_style), Paragraph("<b>TOTAL PRES</b>", th_style), Paragraph("<b>MDM OPTED</b>", th_style), Paragraph("<b>HAND WASH</b>", th_style), Paragraph("<b>MILK DIST</b>", th_style), Paragraph("<b>FRUIT DIST</b>", th_style), Paragraph("<b>SUPPL RCVD</b>", th_style), Paragraph("<b>WHEAT (KG)</b>", th_style), Paragraph("<b>RICE (KG)</b>", th_style), Paragraph("<b>CONV COST</b>", th_style)]
            reg_table_rows = [reg_headers]
            
            y_val = int(y_name); months_num_map = {'January':1, 'February':2, 'March':3, 'April':4, 'May':5, 'June':6, 'July':7, 'August':8, 'September':9, 'October':10, 'November':11, 'December':12}
            m_num = months_num_map[m_name]
            months_days_count = {'January':31, 'February':29 if (y_val%4==0 and (y_val%100!=0 or y_val%400==0)) else 28, 'March':31, 'April':30, 'May':31, 'June':30, 'July':31, 'August':31, 'September':30, 'October':31, 'November':30, 'December':31}
            max_days = months_days_count.get(m_name, 31)
            
            for d in range(1, max_days + 1):
                try:
                    from datetime import datetime
                    dt_obj = datetime(y_val, m_num, d); day_name = dt_obj.strftime('%A'); w_day = dt_obj.weekday()
                except Exception: day_name = "Sunday"; w_day = 6
                
                row_val = None
                for r_item in filtered_rows:
                    if str(r_item.get('Date', '')).strip().split('.') == str(d):
                        row_val = r_item
                
                if w_day == 6:
                    reg_table_rows.append([Paragraph(f"{d}", td_norm), Paragraph("Sunday", td_norm), Paragraph("---", td_norm), Paragraph("<font color='red'>HOLIDAY</font>", td_bold), Paragraph("---", td_norm), Paragraph("---", td_norm), Paragraph("---", td_norm), Paragraph("---", td_norm), Paragraph("---", td_norm), Paragraph("---", td_norm), Paragraph("Rs.0.00", td_norm)])
                    continue
                    
                if row_val is not None:
                    opt_txt = str(row_val.get('MDM Opted', '0')).strip()
                    is_h = 'HOLIDAY' in opt_txt.upper() or opt_txt in ['', '0', 'nan']
                    opt_html = f"<font color='red'>HOLIDAY</font>" if is_h else opt_txt
                    
                    reg_table_rows.append([
                        Paragraph(str(d), td_norm), Paragraph(day_name[:3], td_norm),
                        Paragraph('---' if is_h else str(row_val.get('Total Present', '0')), td_norm),
                        Paragraph(opt_html, td_bold if is_h else td_norm),
                        Paragraph('---' if is_h else str(row_val.get('Hand Wash', '0')), td_norm),
                        Paragraph('---' if is_h else str(row_val.get('Milk Distributed', 'NO')), td_norm),
                        Paragraph('---' if is_h else str(row_val.get('Fruit Distributed', '0')), td_norm),
                        Paragraph('---' if is_h else str(row_val.get('Supplement Served', '0')), td_norm),
                        Paragraph('---' if is_h else f"{float(row_val.get('Wheat_KG',0) or 0):.2f}", td_norm),
                        Paragraph('---' if is_h else f"{float(row_val.get('Rice_KG',0) or 0):.2f}", td_norm),
                        Paragraph('---' if is_h else f"Rs.{float(row_val.get('Conversion Cost',0) or 0):.2f}", td_bold)
                    ])
                else:
                    reg_table_rows.append([Paragraph(str(d), td_norm), Paragraph(day_name[:3], td_norm), Paragraph("0", td_norm), Paragraph("Not Fed", td_norm), Paragraph("0", td_norm), Paragraph("NO", td_norm), Paragraph("0", td_norm), Paragraph("0", td_norm), Paragraph("0.00", td_norm), Paragraph("0.00", td_norm), Paragraph("Rs.0.00", td_norm)])
                    
            t_register = Table(reg_table_rows, colWidths=[50, 65, 75, 80, 70, 70, 75, 80, 80, 80, 85], repeatRows=1)
            t_style_rules = [('GRID', (0,0), (-1,-1), 0.8, colors.HexColor("#595959")), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('BACKGROUND', (0,0), (-1,0), BROWN_THEME), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('TOPPADDING', (0,0), (-1,-1), 5), ('BOTTOMPADDING', (0,0), (-1,-1), 5)]
            for i in range(1, len(reg_table_rows)):
                if i % 2 == 0: t_style_rules.append(('BACKGROUND', (0, i), (-1, i), LIGHT_GOLD))
            t_register.setStyle(TableStyle(t_style_rules))
            pdf_story.append(t_register); pdf_story.append(Spacer(1, 45))
            
            w_sig_panel = 390
            t_sig = Table([[Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)], [Paragraph("MDM IN-CHARGE SIGNATURE", td_bold), Paragraph("HEADMASTER SEAL & SIGNATURE", td_bold)]], colWidths=[w_sig_panel, w_sig_panel])
            t_sig.setStyle(TableStyle([('GRID', (0,0), (-1,-1), 0, colors.white), ('VALIGN', (0,0), (-1,-1), 'BOTTOM'), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('TOPPADDING', (0,0), (-1,-1), 10)]))
            pdf_story.append(t_sig)
            
            def draw_ledger_decorations(canvas, document):
                canvas.saveState()
                if os.path.exists(get_exe_safe_path("basic.png")): canvas.drawImage(get_exe_safe_path("basic.png"), 25, 520, width=52, height=52, mask='auto')
                logo_p = get_exe_safe_path('logo.png')
                if os.path.exists(logo_p):
                    canvas.drawImage(logo_p, 765, 520, width=52, height=52, mask='auto')
                    canvas.saveState(); canvas.setFillAlpha(0.06); canvas.drawImage(logo_p, 296, 145, width=250, height=250, mask='auto'); canvas.restoreState()
                canvas.restoreState()
                
            doc_pdf.build(pdf_story, onFirstPage=draw_ledger_decorations)
            self.popup('Report Hub', f"MDM Monthly MPR Report Compiled Successfully!\nSaved: {out_pdf_name}")
            open_file_cross_platform(out_pdf_name)
        except Exception as ex: self.popup('Print Error', f"MPR PDF Compilation Failed: {str(ex)}")

# 📋 🏛️ [BRC OFFICE MONTHLY MDM REPORT: EDITABLE PREVIEW + ATTRACTIVE PDF]
    def open_brc_mdm_report_preview_popup(self):
        is_mob = (kivy_platform != 'win')
        m_name = self.mdm_month_spinner.text.strip()
        y_val = int(self.mdm_year_spinner.text.strip())
        target_period = f"{m_name}-{y_val}".lower()

        months_num = {'January':1, 'February':2, 'March':3, 'April':4, 'May':5, 'June':6, 'July':7, 'August':8, 'September':9, 'October':10, 'November':11, 'December':12}
        m_num = months_num[m_name]

        # 1. MDM_Database.xlsx से चुने गए माह-साल का डेटा निकालें
        filtered_rows = []
        if os.path.exists('MDM_Database.xlsx'):
            try:
                df_m = pd.read_excel('MDM_Database.xlsx', dtype=str)
                seen_dates = set()
                for _, r_m in df_m.iterrows():
                    if str(r_m.get('Month-Year', '')).strip().lower() == target_period:
                        d_k = str(r_m.get('Date', '')).strip().split('.')[0].strip()
                        if d_k and d_k not in seen_dates:
                            seen_dates.add(d_k)
                            filtered_rows.append(dict(r_m))
            except Exception:
                pass

        # तारीख के अनुसार क्रमबद्ध करें
        filtered_rows.sort(key=lambda x: int(str(x.get('Date', '0')).split('.')[0].strip() or 0))

        working_rows = [
            r for r in filtered_rows
            if str(r.get('MDM Opted', '')).strip().upper() not in ['', '0', 'NAN', 'NONE', 'HOLIDAY']
        ]

        all_r = self._get_mdm_all_rates()
        tot_days = len(working_rows)
        tot_beneficiaries = sum(int(float(str(r.get('MDM Opted', 0)).strip() or 0)) for r in working_rows)
        tot_fruits = sum(int(float(str(r.get('Fruit Distributed', 0)).strip() or 0)) for r in working_rows)
        tot_conv_cost = sum(float(str(r.get('Conversion Cost', 0)).strip() or 0) for r in working_rows)
        tot_wheat = sum(float(str(r.get('Wheat_KG', 0)).strip() or 0) for r in working_rows)
        tot_rice = sum(float(str(r.get('Rice_KG', 0)).strip() or 0) for r in working_rows)

        # शुक्रवार (या शुक्रवार को अवकाश होने पर शनिवार) की Halwa तिथियाँ व गणना निकालें
        halwa_entries = []
        for r in working_rows:
            d_int = int(str(r.get('Date', '0')).split('.')[0].strip() or 0)
            dy_str = str(r.get('Day', '')).strip()
            sp_cnt = int(float(str(r.get('Supplement Served', 0)).strip() or 0))
            ref_fri_d = d_int if dy_str == 'Friday' else (d_int - 1 if dy_str == 'Saturday' else 0)

            if dy_str in ('Friday', 'Saturday') and ref_fri_d >= 1 and self._is_nutrient_halwa_period(y_val, m_num, ref_fri_d):
                if dy_str == 'Saturday' and sp_cnt <= 0:
                    continue
                h_type, h_rate = self._get_friday_halwa_info(ref_fri_d)
                if sp_cnt <= 0:
                    sp_cnt = int(float(str(r.get('MDM Opted', 0)).strip() or 0))
                halwa_entries.append({
                    'date': f"{d_int:02d}-{m_num:02d}-{y_val}",
                    'count': str(sp_cnt),
                    'type': 'Meetha Halwa' if 'Meetha' in h_type else 'Namkeen Halwa',
                    'rate': f"{h_rate:.2f}".rstrip('0').rstrip('.'),
                    'amount': f"{sp_cnt * h_rate:.2f}"
                })

        # 2. Cook_Members_Database.xlsx से रसोइयों की सूची निकालें
        cook_entries = []
        if os.path.exists('Cook_Members_Database.xlsx'):
            try:
                df_c = pd.read_excel('Cook_Members_Database.xlsx', dtype=str)
                seen_cooks = set()
                for _, rc in df_c.iterrows():
                    cn = str(rc.get('Cook Name', '')).strip().upper()
                    if cn and cn not in ['NAN', 'NONE'] and cn not in seen_cooks:
                        seen_cooks.add(cn)
                        cook_entries.append({'name': cn, 'honorarium': '3000/-', 'remark': ''})
            except Exception:
                pass
        if not cook_entries:
            cook_entries = [{'name': '', 'honorarium': '3000/-', 'remark': ''} for _ in range(3)]

        # 3. Editable Preview Popup बनाएं
        pl = BoxLayout(orientation='vertical', padding=dp(12) if is_mob else 16, spacing=dp(8))
        lbl_top = Label(
            text=f"BRC Office Monthly MDM Report ({m_name} {y_val}) — Check & Edit Before Print:",
            color=(1, 1, 0.7, 1),
            bold=True,
            font_size=sp(13) if is_mob else 13.5,
            size_hint_y=None,
            height=dp(28)
        )
        pl.add_widget(lbl_top)

        sc = ScrollView(do_scroll_x=False, do_scroll_y=True)
        form_box = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(8), padding=dp(4))
        form_box.bind(minimum_height=form_box.setter('height'))

        summary_fields_cfg = [
            ('tot_work_days', '1. Mah me Kul Karya Diwas (Working Days):', str(tot_days)),
            ('tot_mdm_days', '2. Kul MDM Sanchalan ke Dino ki Sankhya:', str(tot_days)),
            ('tot_benef', '3. Kul Labharthi (Total MDM Beneficiaries):', str(tot_beneficiaries)),
            ('tot_fruits', f"4. Mah me Kul Fal Vitran (Fruits @ Rs.{all_r['fruit']:.2f}):", str(tot_fruits)),
            ('fruit_cost', '   -> Kul Fal Vyay Dhanrashi (Rs.):', f"{tot_fruits * all_r['fruit']:.2f}"),
            ('conv_cost', f"5. Mah me Vyay Conversion Cost (@ Rs.{all_r['conv']:.2f}):", f"{tot_conv_cost:.2f}"),
            ('wheat_kg', '6. Mah me Upbhog Gehun / Wheat (KG):', f"{tot_wheat:.3f}"),
            ('rice_kg', '7. Mah me Upbhog Chawal / Rice (KG):', f"{tot_rice:.3f}")
        ]
        summary_inputs = {}
        for k_id, lbl_t, def_v in summary_fields_cfg:
            rw = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
            lb = Label(text=lbl_t, color=(1, 1, 1, 1), bold=True, font_size=sp(12), size_hint_x=0.64, halign='left')
            lb.bind(size=lb.setter('text_size'))
            ti = CustomText(text=def_v, multiline=False, halign='center', size_hint_x=0.36)
            rw.add_widget(lb); rw.add_widget(ti)
            form_box.add_widget(rw)
            summary_inputs[k_id] = ti

        # Section B: Additional Nutrition (Halwa) Editable Rows
        form_box.add_widget(Label(
            text=f"--- ADDITIONAL NUTRITION (HALWA) (1st/3rd Fri: Meetha @{all_r['meetha']:.0f} | 2nd/4th Fri: Namkeen @{all_r['namkeen']:.0f}) ---",
            color=(0.5, 1, 0.7, 1), bold=True, font_size=sp(11.5), size_hint_y=None, height=dp(26)
        ))
        halwa_widgets = []
        for h_item in halwa_entries:
            hr = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
            in_dt = CustomText(text=h_item['date'], size_hint_x=0.24, halign='center', multiline=False)
            in_cnt = CustomText(text=h_item['count'], size_hint_x=0.18, halign='center', multiline=False)
            sp_tp = CustomSpinner(text=h_item['type'], values=('Meetha Halwa', 'Namkeen Halwa'), size_hint_x=0.28)
            in_rt = CustomText(text=h_item['rate'], size_hint_x=0.12, halign='center', multiline=False)
            in_am = CustomText(text=h_item['amount'], size_hint_x=0.18, halign='center', multiline=False)

            def _recalc_halwa_row(ins=None, val=None, c_w=in_cnt, t_w=sp_tp, r_w=in_rt, a_w=in_am):
                if ins == t_w:
                    r_now = self._get_mdm_all_rates()
                    r_w.text = f"{r_now['meetha']:.2f}".rstrip('0').rstrip('.') if 'Meetha' in t_w.text else f"{r_now['namkeen']:.2f}".rstrip('0').rstrip('.')
                try:
                    a_w.text = f"{float(c_w.text.strip() or 0) * float(r_w.text.strip() or 0):.2f}"
                except Exception:
                    pass

            in_cnt.bind(text=_recalc_halwa_row)
            in_rt.bind(text=_recalc_halwa_row)
            sp_tp.bind(text=_recalc_halwa_row)

            hr.add_widget(in_dt); hr.add_widget(in_cnt); hr.add_widget(sp_tp); hr.add_widget(in_rt); hr.add_widget(in_am)
            form_box.add_widget(hr)
            halwa_widgets.append((in_dt, in_cnt, sp_tp, in_rt, in_am))

        # Section C: Cook-cum-Helper Honorarium Editable Rows
        form_box.add_widget(Label(text='--- RASOIYA (COOK-CUM-HELPER) HONORARIUM DETAILS ---', color=(1, 0.85, 0.5, 1), bold=True, font_size=sp(12), size_hint_y=None, height=dp(26)))
        cook_widgets = []
        for idx_c, c_item in enumerate(cook_entries, start=1):
            cr = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
            lbl_sn = Label(text=f"{idx_c}.", color=(1, 1, 1, 1), bold=True, size_hint_x=0.08)
            in_cn = CustomText(text=c_item['name'], hint_text='Cook Name', size_hint_x=0.44, multiline=False)
            in_hm = CustomText(text=c_item['honorarium'], hint_text='3000/-', size_hint_x=0.22, halign='center', multiline=False)
            in_rm = CustomText(text=c_item['remark'], hint_text='Abhiyukti / Remark', size_hint_x=0.26, multiline=False)
            cr.add_widget(lbl_sn); cr.add_widget(in_cn); cr.add_widget(in_hm); cr.add_widget(in_rm)
            form_box.add_widget(cr)
            cook_widgets.append((in_cn, in_hm, in_rm))

        sc.add_widget(form_box)
        pl.add_widget(sc)

        btn_bar = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44))
        btn_gen_pdf = Button(text='🖨️ PRINT BRC REPORT PDF', background_normal='', background_color=(0.05, 0.58, 0.25, 1), bold=True, font_size=sp(12.5))
        btn_cls = Button(text='CLOSE', size_hint_x=0.35, background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12.5))
        btn_bar.add_widget(btn_gen_pdf); btn_bar.add_widget(btn_cls)
        pl.add_widget(btn_bar)
        pop = Popup(
            title=f'BRC Office Monthly MDM Statement ({m_name} {y_val})',
            content=pl,
            size_hint=(0.96, 0.90) if is_mob else (0.76, 0.88),
            auto_dismiss=False,
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_cls.bind(on_press=pop.dismiss)

        def _build_brc_report_pdf(x):
            import tempfile
            from kivy.core.text import Label as CoreLabel
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer, Image as RLImage
            from reportlab.lib.styles import ParagraphStyle
            from reportlab.lib import colors

            temp_pngs_created = []

            def _hi_img(hindi_text, font_px=26, color_rgba=(0, 0, 0, 1), is_bold=True, align_mode='CENTER', max_w_pt=540):
                import tempfile
                from reportlab.platypus import Image as RLImage
                tmp_png = tempfile.NamedTemporaryFile(delete=False, suffix='.png').name
                temp_pngs_created.append(tmp_png)

                txt_s = str(hindi_text)
                r_c = int(color_rgba[0] * 255)
                g_c = int(color_rgba[1] * 255)
                b_c = int(color_rgba[2] * 255)

                if kivy_platform == 'win':
                    import ctypes
                    from ctypes import wintypes
                    from PIL import Image as PILImage

                    gdi32 = ctypes.windll.gdi32
                    user32 = ctypes.windll.user32
                    hdc_screen = user32.GetDC(0)
                    hdc = gdi32.CreateCompatibleDC(hdc_screen)

                    hfont = gdi32.CreateFontW(
                        -int(font_px * 1.35), 0, 0, 0,
                        700 if is_bold else 400,
                        0, 0, 0, 1, 0, 0, 5, 0, "Nirmala UI"
                    )
                    old_font = gdi32.SelectObject(hdc, hfont)

                    rect = wintypes.RECT(0, 0, 2400, 300)
                    user32.DrawTextW(hdc, txt_s, len(txt_s), ctypes.byref(rect), 0x00000400 | 0x00000020)
                    w_px = max(rect.right + 12, 20)
                    h_px = max(rect.bottom + 8, 20)

                    class BITMAPINFOHEADER(ctypes.Structure):
                        _fields_ = [
                            ('biSize', wintypes.DWORD), ('biWidth', wintypes.LONG), ('biHeight', wintypes.LONG),
                            ('biPlanes', wintypes.WORD), ('biBitCount', wintypes.WORD), ('biCompression', wintypes.DWORD),
                            ('biSizeImage', wintypes.DWORD), ('biXPelsPerMeter', wintypes.LONG), ('biYPelsPerMeter', wintypes.LONG),
                            ('biClrUsed', wintypes.DWORD), ('biClrImportant', wintypes.DWORD)
                        ]

                    bmi = BITMAPINFOHEADER()
                    bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
                    bmi.biWidth = w_px
                    bmi.biHeight = -h_px
                    bmi.biPlanes = 1
                    bmi.biBitCount = 32

                    bits = ctypes.c_void_p()
                    hbmp = gdi32.CreateDIBSection(hdc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
                    old_bmp = gdi32.SelectObject(hdc, hbmp)

                    is_white_txt = (r_c > 200 and g_c > 200 and b_c > 200)
                    bg_brush = gdi32.CreateSolidBrush(0x000000 if is_white_txt else 0xFFFFFF)
                    fill_r = wintypes.RECT(0, 0, w_px, h_px)
                    user32.FillRect(hdc, ctypes.byref(fill_r), bg_brush)
                    gdi32.DeleteObject(bg_brush)

                    gdi32.SetBkMode(hdc, 1)
                    gdi32.SetTextColor(hdc, (b_c << 16) | (g_c << 8) | r_c)
                    draw_r = wintypes.RECT(4, 2, w_px - 4, h_px - 2)
                    user32.DrawTextW(hdc, txt_s, len(txt_s), ctypes.byref(draw_r), 0x00000020)

                    raw_buf = ctypes.string_at(bits, w_px * h_px * 4)
                    im = PILImage.frombuffer('RGBA', (w_px, h_px), raw_buf, 'raw', 'BGRA', 0, 1).copy()
                    px = im.load()
                    for y_i in range(h_px):
                        for x_i in range(w_px):
                            pr, pg, pb, _ = px[x_i, y_i]
                            if is_white_txt:
                                alpha = max(pr, pg, pb)
                                px[x_i, y_i] = (255, 255, 255, alpha)
                            else:
                                alpha = 255 - min(pr, pg, pb)
                                px[x_i, y_i] = (r_c, g_c, b_c, alpha)

                    bbox = im.getbbox()
                    if bbox:
                        im = im.crop(bbox)
                    im.save(tmp_png, 'PNG')

                    gdi32.SelectObject(hdc, old_bmp)
                    gdi32.DeleteObject(hbmp)
                    gdi32.SelectObject(hdc, old_font)
                    gdi32.DeleteObject(hfont)
                    gdi32.DeleteDC(hdc)
                    user32.ReleaseDC(0, hdc_screen)

                    w_pt = im.width * 0.34
                    h_pt = im.height * 0.34
                
                else:
                    # 📱 Android 100% JNI-Safe Hindi Renderer (No Color/FileOutputStream Crash)
                    import ctypes
                    from jnius import autoclass
                    JString = autoclass('java.lang.String')
                    Paint = autoclass('android.graphics.Paint')
                    Bitmap = autoclass('android.graphics.Bitmap')
                    BitmapConfig = autoclass('android.graphics.Bitmap$Config')
                    Canvas = autoclass('android.graphics.Canvas')
                    CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')
                    ByteArrayOutputStream = autoclass('java.io.ByteArrayOutputStream')

                    j_txt = JString(str(txt_s))
                    paint = Paint()
                    paint.setAntiAlias(True)
                    paint.setFakeBoldText(bool(is_bold))
                    paint.setTextSize(float(font_px * 1.4))
                    argb_val = ctypes.c_int32((255 << 24) | (int(r_c) << 16) | (int(g_c) << 8) | int(b_c)).value
                    paint.setColor(argb_val)

                    w_px = max(int(paint.measureText(j_txt, 0, j_txt.length())) + 16, 20)
                    fm = paint.getFontMetrics()
                    h_px = max(int(fm.descent - fm.ascent) + 12, 20)

                    cfg_argb = BitmapConfig.valueOf(JString("ARGB_8888"))
                    fmt_png = CompressFormat.valueOf(JString("PNG"))

                    bmp = Bitmap.createBitmap(int(w_px), int(h_px), cfg_argb)
                    bmp.eraseColor(0)
                    cvs = Canvas(bmp)
                    cvs.drawText(j_txt, 0, j_txt.length(), 8.0, float(-fm.ascent + 4.0), paint)

                    baos = ByteArrayOutputStream()
                    bmp.compress(fmt_png, 100, baos)
                    png_bytes = bytes(baos.toByteArray())
                    baos.close()
                    bmp.recycle()

                    with open(tmp_png, 'wb') as f_png:
                        f_png.write(png_bytes)

                    w_pt = w_px * 0.34
                    h_pt = h_px * 0.34

                if w_pt > max_w_pt:
                    scale_f = max_w_pt / w_pt
                    w_pt = max_w_pt
                    h_pt = h_pt * scale_f
                img = RLImage(tmp_png, width=w_pt, height=h_pt)
                img.hAlign = align_mode
                return img

            def _eng_name_to_hindi(raw_nm):
                s = str(raw_nm or '').strip()
                if not s or s == '---':
                    return '---'
                # यदि पहले से हिंदी में लिखा है तो वैसा ही लौटाएं
                if any('\u0900' <= ch <= '\u097F' for ch in s):
                    return s

                exact_map = {
                    'MAYA DEVI': 'माया देवी',
                    'OMWATI': 'ओमवती',
                    'RAMSHRI': 'रामश्री',
                    'RAM SHRI': 'रामश्री',
                    'DEVI': 'देवी',
                    'KUMARI': 'कुमारी',
                    'SHRIMATI': 'श्रीमती',
                    'SMT': 'श्रीमती'
                }
                u_s = ' '.join(s.upper().split())
                if u_s in exact_map:
                    return exact_map[u_s]

                # सामान्य भारतीय नामों के लिए शब्द-दर-शब्द हिंदी लिप्यंतरण
                words_out = []
                for w in u_s.split():
                    if w in exact_map:
                        words_out.append(exact_map[w])
                        continue
                    w_low = w.lower()
                    rules = [
                        ('shri', 'श्री'), ('ksh', 'क्ष'), ('tra', 'त्र'), ('gya', 'ज्ञ'),
                        ('bh', 'भ'), ('chh', 'छ'), ('ch', 'च'), ('dh', 'ध'), ('gh', 'घ'),
                        ('jh', 'झ'), ('kh', 'ख'), ('ph', 'फ'), ('sh', 'श'), ('th', 'थ'),
                        ('aa', 'आ'), ('ee', 'ई'), ('oo', 'ऊ'), ('ai', 'ऐ'), ('au', 'औ'),
                        ('k', 'क'), ('g', 'ग'), ('j', 'ज'), ('t', 'त'), ('d', 'द'),
                        ('n', 'न'), ('p', 'प'), ('b', 'ब'), ('m', 'म'), ('y', 'य'),
                        ('r', 'र'), ('l', 'ल'), ('v', 'व'), ('w', 'व'), ('s', 'स'), ('h', 'ह')
                    ]
                    matras = {'a': '', 'i': 'ि', 'u': 'ु', 'e': 'े', 'o': 'ो'}
                    res_w = ''
                    idx = 0
                    while idx < len(w_low):
                        matched = False
                        for pat, dev in rules:
                            if w_low.startswith(pat, idx):
                                res_w += dev
                                idx += len(pat)
                                if idx < len(w_low) and w_low[idx] in matras:
                                    if idx + 1 < len(w_low) and w_low[idx:idx+2] == 'aa':
                                        res_w += 'ा'; idx += 2
                                    elif idx + 1 < len(w_low) and w_low[idx:idx+2] == 'ee':
                                        res_w += 'ी'; idx += 2
                                    elif idx + 1 < len(w_low) and w_low[idx:idx+2] == 'oo':
                                        res_w += 'ू'; idx += 2
                                    else:
                                        res_w += matras[w_low[idx]]; idx += 1
                                matched = True
                                break
                        if not matched:
                            if idx == 0 and w_low[idx] in 'aeiou':
                                init_v = {'a': 'अ', 'e': 'ए', 'i': 'इ', 'o': 'ओ', 'u': 'उ'}
                                res_w += init_v[w_low[idx]]
                            idx += 1
                    if w_low.endswith('i') and res_w.endswith('ि'):
                        res_w = res_w[:-1] + 'ी'
                    words_out.append(res_w or w)
                return ' '.join(words_out)

            out_pdf = f"BRC_MDM_Labharthi_Soochna_{m_name}_{y_val}.pdf"
            try:
                doc = SimpleDocTemplate(out_pdf, pagesize=A4, rightMargin=22, leftMargin=22, topMargin=18, bottomMargin=18)
                story = []

                NAVY = colors.HexColor("#0A3663")
                BROWN = colors.HexColor("#7A3E00")
                LIGHT_BG = colors.HexColor("#F2F7FB")
                GOLD_BG = colors.HexColor("#FFF8E7")

                td_b = ParagraphStyle('Btdb', fontName='Helvetica-Bold', fontSize=10, leading=13, textColor=NAVY, alignment=1)
                td_c = ParagraphStyle('Btdc', fontName='Helvetica', fontSize=9.5, leading=12, textColor=colors.black, alignment=1)

                # विद्यालय शीर्षक
                story.append(Spacer(1, 4))
                story.append(_hi_img("प्राथमिक विद्यालय पनौटा, वज़ीरगंज (बदायूँ)", font_px=36, color_rgba=(0.04, 0.21, 0.39, 1), is_bold=True, align_mode='CENTER', max_w_pt=440))
                story.append(Spacer(1, 2))
                story.append(_hi_img(f"एम.डी.एम. मासिक लाभार्थी सूचना (बी.आर.सी. कार्यालय हेतु)  •  माह: {m_name.upper()} {y_val}", font_px=24, color_rgba=(0, 0, 0, 1), is_bold=True, align_mode='CENTER', max_w_pt=450))
                story.append(Spacer(1, 10))

                # भाग - अ: मासिक एम.डी.एम. लाभार्थी, कन्वर्जन कास्ट एवं खाद्यान्न विवरण
                t1_hdr = Table([[_hi_img("भाग - अ : मासिक एम.डी.एम. लाभार्थी, कन्वर्जन कास्ट एवं खाद्यान्न सारांश", font_px=24, color_rgba=(1, 1, 1, 1), is_bold=True, align_mode='CENTER', max_w_pt=530)]], colWidths=[551], rowHeights=[22])
                t1_hdr.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), NAVY), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
                story.append(t1_hdr)

                all_r = self._get_mdm_all_rates()
                sum_rows = [
                    [
                        _hi_img("क्र.सं.", font_px=22, color_rgba=(1,1,1,1), max_w_pt=40),
                        _hi_img("मद का विवरण", font_px=22, color_rgba=(1,1,1,1), max_w_pt=340),
                        _hi_img("मासिक संख्या / धनराशि (₹)", font_px=22, color_rgba=(1,1,1,1), max_w_pt=130)
                    ],
                    [Paragraph("1", td_c), _hi_img("माह में कुल कार्य दिवस", font_px=22, is_bold=False, align_mode='LEFT', max_w_pt=345), _hi_img(f"{summary_inputs['tot_work_days'].text.strip()} दिवस", font_px=23, color_rgba=(0.04, 0.21, 0.39, 1), max_w_pt=130)],
                    [Paragraph("2", td_c), _hi_img("माह में कुल एम.डी.एम. संचालन के दिनों की संख्या", font_px=22, is_bold=False, align_mode='LEFT', max_w_pt=345), _hi_img(f"{summary_inputs['tot_mdm_days'].text.strip()} दिवस", font_px=23, color_rgba=(0.04, 0.21, 0.39, 1), max_w_pt=130)],
                    [Paragraph("3", td_c), _hi_img("कुल लाभार्थी (एम.डी.एम. भोजन करने वाले छात्र)", font_px=22, is_bold=False, align_mode='LEFT', max_w_pt=345), Paragraph(f"<b>{summary_inputs['tot_benef'].text.strip()}</b>", td_b)],
                    [Paragraph("4", td_c), _hi_img(f"माह में कुल फल वितरण (@ ₹ {all_r['fruit']:.2f})  [कुल व्यय: ₹ {summary_inputs['fruit_cost'].text.strip()}]", font_px=22, is_bold=False, align_mode='LEFT', max_w_pt=350), Paragraph(f"<b>{summary_inputs['tot_fruits'].text.strip()}</b>", td_b)],
                    [Paragraph("5", td_c), _hi_img(f"माह में व्यय कन्वर्जन कास्ट (@ ₹ {all_r['conv']:.2f} प्रति छात्र)", font_px=22, is_bold=False, align_mode='LEFT', max_w_pt=345), _hi_img(f"₹ {summary_inputs['conv_cost'].text.strip()}", font_px=23, color_rgba=(0.04, 0.21, 0.39, 1), max_w_pt=130)],
                    [Paragraph("6", td_c), _hi_img("माह में उपभोग गेहूँ (किलोग्राम में)", font_px=22, is_bold=False, align_mode='LEFT', max_w_pt=345), _hi_img(f"{summary_inputs['wheat_kg'].text.strip()} किग्रा", font_px=23, color_rgba=(0.04, 0.21, 0.39, 1), max_w_pt=130)],
                    [Paragraph("7", td_c), _hi_img("माह में उपभोग चावल (किलोग्राम में)", font_px=22, is_bold=False, align_mode='LEFT', max_w_pt=345), _hi_img(f"{summary_inputs['rice_kg'].text.strip()} किग्रा", font_px=23, color_rgba=(0.04, 0.21, 0.39, 1), max_w_pt=130)]
                ]
                t_sum = Table(sum_rows, colWidths=[45, 366, 140])
                t_sum.setStyle(TableStyle([
                    ('GRID', (0,0), (-1,-1), 0.8, colors.HexColor("#4A4A4A")),
                    ('BACKGROUND', (0,0), (-1,0), NAVY),
                    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, LIGHT_BG]),
                    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                    ('ALIGN', (0,0), (0,-1), 'CENTER'),
                    ('ALIGN', (1,1), (1,-1), 'LEFT'),
                    ('ALIGN', (2,0), (2,-1), 'CENTER'),
                    ('LEFTPADDING', (1,1), (1,-1), 8),
                    ('TOPPADDING', (0,0), (-1,-1), 5),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 5)
                ]))
                story.append(t_sum)
                story.append(Spacer(1, 12))

                # भाग - ब: माह में अतिरिक्त पोषण (हलवा) लाभार्थी विवरण
                t2_hdr = Table([[_hi_img("भाग - ब : माह में अतिरिक्त पोषण (हलवा) लाभार्थी विवरण", font_px=24, color_rgba=(1, 1, 1, 1), is_bold=True, align_mode='CENTER', max_w_pt=530)]], colWidths=[551], rowHeights=[22])
                t2_hdr.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), BROWN), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
                story.append(t2_hdr)

                h_rows = [[
                    _hi_img("क्र.सं.", font_px=21, color_rgba=(1,1,1,1), max_w_pt=36),
                    _hi_img("दिनांक", font_px=21, color_rgba=(1,1,1,1), max_w_pt=80),
                    _hi_img("लाभार्थी संख्या", font_px=21, color_rgba=(1,1,1,1), max_w_pt=75),
                    _hi_img("हलवा का प्रकार (मीठा / नमकीन)", font_px=21, color_rgba=(1,1,1,1), max_w_pt=165),
                    _hi_img("दर (₹)", font_px=21, color_rgba=(1,1,1,1), max_w_pt=60),
                    _hi_img("कुल धनराशि (₹)", font_px=21, color_rgba=(1,1,1,1), max_w_pt=95)
                ]]

                tot_h_cnt, tot_h_amt = 0, 0.0
                for idx_h, (w_dt, w_cn, w_tp, w_rt, w_am) in enumerate(halwa_widgets, start=1):
                    c_v = int(float(w_cn.text.strip() or 0))
                    a_v = float(w_am.text.strip() or 0)
                    tot_h_cnt += c_v
                    tot_h_amt += a_v
                    h_type_hi = "मीठा हलवा" if "Meetha" in w_tp.text else "नमकीन हलवा"
                    h_rows.append([
                        Paragraph(str(idx_h), td_c),
                        Paragraph(w_dt.text.strip(), td_c),
                        Paragraph(str(c_v), td_c),
                        _hi_img(h_type_hi, font_px=21, is_bold=False, max_w_pt=160),
                        _hi_img(f"₹ {w_rt.text.strip()}", font_px=21, is_bold=False, max_w_pt=60),
                        _hi_img(f"₹ {a_v:.2f}", font_px=21, is_bold=False, max_w_pt=95)
                    ])

                # लूप खत्म होने के बाद ही कुल योग जोड़ें
                h_rows.append([
                    Paragraph("", td_c),
                    _hi_img("कुल योग", font_px=22, color_rgba=(0.04, 0.21, 0.39, 1), max_w_pt=80),
                    Paragraph(f"<b>{tot_h_cnt}</b>", td_b),
                    _hi_img(f"प्रथम/तृतीय शुक्र @ ₹{all_r['meetha']:.0f} | द्वितीय/चतुर्थ @ ₹{all_r['namkeen']:.0f}", font_px=20, is_bold=False, max_w_pt=168),
                    Paragraph("<b>---</b>", td_c),
                    _hi_img(f"₹ {tot_h_amt:.2f}", font_px=22, color_rgba=(0.04, 0.21, 0.39, 1), max_w_pt=95)
                ])

                t_halwa = Table(h_rows, colWidths=[40, 90, 80, 176, 65, 100])
                t_halwa.setStyle(TableStyle([
                    ('GRID', (0,0), (-1,-1), 0.8, colors.HexColor("#4A4A4A")),
                    ('BACKGROUND', (0,0), (-1,0), BROWN),
                    ('BACKGROUND', (0,-1), (-1,-1), GOLD_BG),
                    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                    ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                    ('TOPPADDING', (0,0), (-1,-1), 5),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 5)
                ]))
                story.append(t_halwa)
                story.append(Spacer(1, 12))

                # भाग - स: रसोइया मानदेय विवरण
                t3_hdr = Table([[_hi_img("भाग - स : रसोइया (कुक-कम-हेल्पर) मानदेय विवरण", font_px=24, color_rgba=(1, 1, 1, 1), is_bold=True, align_mode='CENTER', max_w_pt=530)]], colWidths=[551], rowHeights=[22])
                t3_hdr.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), NAVY), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
                story.append(t3_hdr)

                c_rows = [[
                    _hi_img("क्रमांक", font_px=21, color_rgba=(1,1,1,1), max_w_pt=65),
                    _hi_img("रसोइया का नाम", font_px=21, color_rgba=(1,1,1,1), max_w_pt=220),
                    _hi_img("मासिक मानदेय (₹)", font_px=21, color_rgba=(1,1,1,1), max_w_pt=110),
                    _hi_img("अभियुक्ति", font_px=21, color_rgba=(1,1,1,1), max_w_pt=110)
                ]]
                for idx_k, (w_cn, w_hm, w_rm) in enumerate(cook_widgets, start=1):
                    rm_txt = w_rm.text.strip()
                    hm_txt = w_hm.text.strip() or "3000/-"
                    cook_hi_name = _eng_name_to_hindi(w_cn.text.strip())
                    c_rows.append([
                        Paragraph(str(idx_k), td_c),
                        _hi_img(cook_hi_name, font_px=23, color_rgba=(0.04, 0.21, 0.39, 1), is_bold=True, max_w_pt=220),
                        _hi_img(f"₹ {hm_txt}", font_px=21, is_bold=False, max_w_pt=110),
                        _hi_img(rm_txt, font_px=21, is_bold=False, max_w_pt=110) if rm_txt else Paragraph("", td_c)
                    ])
                t_cook = Table(c_rows, colWidths=[75, 236, 120, 120])
                t_cook.setStyle(TableStyle([
                    ('GRID', (0,0), (-1,-1), 0.8, colors.HexColor("#4A4A4A")),
                    ('BACKGROUND', (0,0), (-1,0), NAVY),
                    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, LIGHT_BG]),
                    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                    ('TOPPADDING', (0,0), (-1,-1), 5),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 5)
                ]))
                story.append(t_cook)
                story.append(Spacer(1, 28))

                t_sig = Table([
                    [Paragraph("________________________", td_c), Paragraph("________________________", td_c)],
                    [_hi_img("हस्ताक्षर एम.डी.एम. प्रभारी", font_px=22, is_bold=True, max_w_pt=250), _hi_img("हस्ताक्षर व मुहर प्रधानाध्यापक", font_px=22, is_bold=True, max_w_pt=250)]
                ], colWidths=[275.5, 275.5])
                t_sig.setStyle(TableStyle([('ALIGN', (0,0), (-1,-1), 'CENTER'), ('VALIGN', (0,0), (-1,-1), 'MIDDLE')]))
                story.append(t_sig)

                def _draw_brc_bg(canvas, document):
                    canvas.saveState()
                    if os.path.exists(get_exe_safe_path("basic.png")):
                        canvas.drawImage(get_exe_safe_path("basic.png"), 22, 785, width=42, height=40, mask='auto')
                    logo_p = get_exe_safe_path("logo.png")
                    if os.path.exists(logo_p):
                        canvas.drawImage(logo_p, 530, 785, width=42, height=40, mask='auto')
                        canvas.saveState(); canvas.setFillAlpha(0.04)
                        canvas.drawImage(logo_p, 172, 296, width=250, height=250, mask='auto')
                        canvas.restoreState()
                    canvas.restoreState()

                doc.build(story, onFirstPage=_draw_brc_bg)
                pop.dismiss()
                self.popup('BRC Report Ready', f"✅ बी.आर.सी. कार्यालय मासिक रिपोर्ट तैयार!\nसहेजी गई: {out_pdf}")
                open_file_cross_platform(out_pdf)
            except Exception as pe:
                self.popup('Print Error', str(pe))
            finally:
                for tp in temp_pngs_created:
                    try:
                        if os.path.exists(tp):
                            os.remove(tp)
                    except Exception:
                        pass

        btn_gen_pdf.bind(on_press=_build_brc_report_pdf)
        pop.open()
      
    ### 🛠️ भाग 2: पूर्ण संरेखित एवं ग्रिड लाइन्स युक्त वित्तीय लेज़र इंजन (`generate_mdm_ledger_report_pdf`)
    def generate_mdm_ledger_report_pdf(self, is_annual=False):
        import os
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors
        
        m_name = self.mdm_month_spinner.text.strip()
        y_name = self.mdm_year_spinner.text.strip()
        MDM_ACC_FILE = 'MDM_Account_Database.xlsx'
        
        if not os.path.exists(MDM_ACC_FILE):
            self.popup('Alert', 'Financial Ledger Database is completely empty!'); return
            
        try:
            df_l = pd.read_excel(MDM_ACC_FILE, dtype=str)
            
            rev_months_map = {'01':'JANUARY', '02':'FEBRUARY', '03':'MARCH', '04':'APRIL', '05':'MAY', '06':'JUNE', '07':'JULY', '08':'AUGUST', '09':'SEPTEMBER', '10':'OCTOBER', '11':'NOVEMBER', '12':'DECEMBER'}
            display_month_heading = m_name.upper()
            
            valid_rows = []
            if is_annual:
                for _, r_item in df_l.iterrows():
                    if str(y_name) in str(r_item.get('Received Date', '')):
                        valid_rows.append(dict(r_item))
                heading_title_text = f"ANNUAL COOPERATIVE FINANCIAL PASSBOOK LEDGER  •  YEAR: {y_name}"
                out_pdf_name = f"MDM_Annual_Financial_Ledger_{y_name}.pdf"
            else:
                try:
                    scr_date_parts = self.f_rec_date.text.strip().split('-')
                    target_m_code = str(scr_date_parts[1]).strip()
                    target_y_code = str(scr_date_parts[2]).strip()
                    display_month_heading = rev_months_map.get(target_m_code, m_name.upper())
                except Exception:
                    months_numeric_indices = {'January':'01', 'February':'02', 'March':'03', 'April':'04', 'May':'05', 'June':'06', 'July':'07', 'August':'08', 'September':'09', 'October':'10', 'November':'11', 'December':'12'}
                    target_m_code = months_numeric_indices.get(m_name, '10')
                    target_y_code = str(y_name)
                    display_month_heading = m_name.upper()
                
                for _, r_item in df_l.iterrows():
                    raw_date_str = str(r_item.get('Received Date', '')).strip()
                    if '-' in raw_date_str:
                        date_parts = raw_date_str.split('-')
                        if len(date_parts) == 3:
                            c_month = str(date_parts[1]).strip()
                            c_year = str(date_parts[2]).strip()
                            if c_month == target_m_code and c_year == target_y_code:
                                valid_rows.append(dict(r_item))
                                
                heading_title_text = f"MONTHLY PASSBOOK FINANCIAL LEDGER  •  PERIOD: {display_month_heading} {target_y_code}"
                out_pdf_name = f"MDM_Monthly_Financial_Ledger_{display_month_heading}_{target_y_code}.pdf"
                
            if not valid_rows:
                self.popup('No Transactions', 'No financial ledger records found for the selected period.'); return
            filtered_df = pd.DataFrame(valid_rows)
                   
            heads_to_track = ['Conversion Cost', 'Fruits Cost', 'MME', 'Nutrition Supplement Cost', 'Interest', 'LPG Subsidy', 'Others']
            summary_received_dict = {h: 0.00 for h in heads_to_track}
            summary_used_dict = {h: 0.00 for h in heads_to_track}
            summary_final_dict = {h: 0.00 for h in heads_to_track}
            
            for r_row in valid_rows:
                t_type = str(r_row.get('Transaction Type', '')).strip()
                if t_type in heads_to_track:
                    try: summary_received_dict[t_type] += float(str(r_row.get('Amount Received', 0)).strip() or 0)
                    except Exception: pass
                    try: summary_used_dict[t_type] += abs(float(str(r_row.get('Expenditure Amount', 0)).strip() or 0))
                    except Exception: pass
                    try: summary_final_dict[t_type] = float(str(r_row.get('Final Balance', 0)).strip() or 0)
                    except Exception: pass
                    
            doc_pdf = SimpleDocTemplate(out_pdf_name, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=15)
            pdf_story = []
            
            NAVY_THEME = colors.HexColor("#0A3663"); LIGHT_BLUE = colors.HexColor("#EBF3FA")
            h_main = ParagraphStyle('H_M_L', fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=NAVY_THEME, alignment=1)
            h_sub = ParagraphStyle('H_S_L', fontName='Helvetica-Bold', fontSize=10.5, leading=14, textColor=colors.black, alignment=1)
            th_style = ParagraphStyle('T_H_L', fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=colors.white, alignment=1)
            td_bold = ParagraphStyle('T_D_B_L', fontName='Helvetica-Bold', fontSize=8, leading=10.5, textColor=colors.black, alignment=1)
            td_norm = ParagraphStyle('T_D_N_L', fontName='Helvetica', fontSize=8, leading=10.5, textColor=colors.black, alignment=1)
            
            smry_title = ParagraphStyle('S_T_L', fontName='Helvetica-Bold', fontSize=10, leading=13, textColor=NAVY_THEME, alignment=1)
            smry_val_rcvd = ParagraphStyle('S_V_R', fontName='Helvetica', fontSize=9, leading=12, textColor=colors.HexColor("#1B5E20"), alignment=1)
            smry_val_used = ParagraphStyle('S_V_U', fontName='Helvetica', fontSize=9, leading=12, textColor=colors.HexColor("#B71C1C"), alignment=1)
            smry_val_bal = ParagraphStyle('S_V_B', fontName='Helvetica-Bold', fontSize=9.5, leading=12, textColor=colors.HexColor("#0D47A1"), alignment=1)
            
            pdf_story.append(Spacer(1, 15))
            pdf_story.append(Paragraph("<b>PRIMARY SCHOOL PANAUTA, WAZIRGANJ (BUDAUN)</b>", h_main))
            pdf_story.append(Paragraph(f"<b>{heading_title_text}</b>", h_sub))
            pdf_story.append(Spacer(1, 12))
            
            # ✨ [महा-सुधार]: 4-कतारों का मैट्रिक्स बनाया गया ताकि Received, Used और Balance के बीच ग्रिड लाइन्स आ सकें
            row_heads = [Paragraph(f"<b>{h.upper()}</b>", smry_title) for h in heads_to_track]
            row_rcvd = [Paragraph(f"Rcvd: {summary_received_dict[h]:.0f}", smry_val_rcvd) for h in heads_to_track]
            row_used = [Paragraph(f"Used: {summary_used_dict[h]:.0f}", smry_val_used) for h in heads_to_track]
            row_bal = [Paragraph(f"<b>Bal: {summary_final_dict[h]:.1f}</b>", smry_val_bal) for h in heads_to_track]
            
            summary_matrix = [row_heads, row_rcvd, row_used, row_bal]
            
            # निचली टेबल के बिल्कुल बराबर ८१० पॉइंट्स की एब्सोल्यूट चौड़ाई सिंक
            w_box_unit = 810 / 7
            t_summary = Table(summary_matrix, colWidths=[140, 110, 110, 120, 110, 110, 110])
            
            # ✨ [ग्रिड लाइन्स सिंक फिक्स]: समरी मैट्रिक्स की प्रत्येक आंतरिक कतार के बीच डार्क ग्रिड बॉर्डर लॉक
            t_summary.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 1.2, NAVY_THEME), 
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#F0F5FA")), 
                ('BACKGROUND', (0,1), (-1,1), colors.HexColor("#E8F5E9")), # Received रो हल्का हरा बैकग्राउंड
                ('BACKGROUND', (0,2), (-1,2), colors.HexColor("#FFEBEE")), # Used रो हल्का लाल बैकग्राउंड
                ('BACKGROUND', (0,3), (-1,3), colors.HexColor("#E3F2FD")), # Balance रो हल्का नीला बैकग्राउंड
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), 
                ('ALIGN', (0,0), (-1,-1), 'CENTER'), 
                ('TOPPADDING', (0,0), (-1,-1), 5), 
                ('BOTTOMPADDING', (0,0), (-1,-1), 5)
            ]))
            pdf_story.append(t_summary); pdf_story.append(Spacer(1, 15))
            
            # 📜 निचली दिनांकवार लेज़र तालिका (CHEQUE ISSUED TO कॉलम सहित - कुल चौड़ाई 810pt)
            reg_headers = [
                Paragraph("<b>TX TYPE</b>", th_style),
                Paragraph("<b>REC DATE</b>", th_style),
                Paragraph("<b>OPENING</b>", th_style),
                Paragraph("<b>RECEIVED</b>", th_style),
                Paragraph("<b>TOTAL BAL</b>", th_style),
                Paragraph("<b>EXP DATE</b>", th_style),
                Paragraph("<b>EXPENSE</b>", th_style),
                Paragraph("<b>CHEQUE ISSUED TO</b>", th_style),
                Paragraph("<b>CHEQUE NO</b>", th_style),
                Paragraph("<b>FINAL BAL</b>", th_style)
            ]
            reg_table_rows = [reg_headers]

            for idx, r in filtered_df.iterrows():
                issued_to_str = str(r.get('Cheque Issued To', '---')).strip()
                if issued_to_str.lower() in ['', 'nan', 'none']:
                    issued_to_str = '---'

                reg_table_rows.append([
                    Paragraph(str(r.get('Transaction Type', '')), td_norm),
                    Paragraph(str(r.get('Received Date', '')), td_norm),
                    Paragraph(f"{float(r.get('Opening Balance', 0)):.2f}", td_norm),
                    Paragraph(f"+{float(r.get('Amount Received', 0)):.2f}", td_bold),
                    Paragraph(f"{float(r.get('Total Balance', 0)):.2f}", td_norm),
                    Paragraph(str(r.get('Expenditure Date', '')), td_norm),
                    Paragraph(f"-{float(r.get('Expenditure Amount', 0)):.2f}", td_bold),
                    Paragraph(issued_to_str.upper(), td_bold),
                    Paragraph(str(r.get('Cheque No', '')), td_norm),
                    Paragraph(f"<b>{float(r.get('Final Balance', 0)):.2f}</b>", td_bold)
                ])

            t_register = Table(reg_table_rows, colWidths=[112, 66, 70, 72, 72, 66, 72, 120, 75, 85], repeatRows=1)
            t_style_rules = [('GRID', (0,0), (-1,-1), 0.8, colors.HexColor("#595959")), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('BACKGROUND', (0,0), (-1,0), NAVY_THEME), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('TOPPADDING', (0,0), (-1,-1), 6), ('BOTTOMPADDING', (0,0), (-1,-1), 6)]
            for i in range(1, len(reg_table_rows)):
                if i % 2 == 0: t_style_rules.append(('BACKGROUND', (0, i), (-1, i), LIGHT_BLUE))
            t_register.setStyle(TableStyle(t_style_rules))
            pdf_story.append(t_register); pdf_story.append(Spacer(1, 45))
            
            w_sig_panel = 390
            t_sig = Table([[Paragraph("________________________", td_bold), Paragraph("________________________", td_bold)], [Paragraph("MDM IN-CHARGE SIGNATURE", td_bold), Paragraph("HEADMASTER SEAL & SIGNATURE", td_bold)]], colWidths=[w_sig_panel, w_sig_panel])
            t_sig.setStyle(TableStyle([('GRID', (0,0), (-1,-1), 0, colors.white), ('VALIGN', (0,0), (-1,-1), 'BOTTOM'), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('TOPPADDING', (0,0), (-1,-1), 10)]))
            pdf_story.append(t_sig)
            
            def draw_ledger_decorations(canvas, document):
                canvas.saveState()
                if os.path.exists(get_exe_safe_path("basic.png")):
                    canvas.drawImage(get_exe_safe_path("basic.png"), 25, 520, width=52, height=52, mask='auto')
                logo_p = get_exe_safe_path('logo.png')
                if os.path.exists(logo_p):
                    canvas.drawImage(logo_p, 765, 520, width=52, height=52, mask='auto')
                    canvas.saveState()
                    canvas.setFillAlpha(0.06)
                    canvas.drawImage(logo_p, 296, 145, width=250, height=250, mask='auto')
                    canvas.restoreState()
                canvas.restoreState()
                
            doc_pdf.build(pdf_story, onFirstPage=draw_ledger_decorations)
            self.popup('Report Hub', f"MDM Financial Passbook Report Compiled Successfully!\nSaved: {out_pdf_name}")
            open_file_cross_platform(out_pdf_name)
        except Exception as ex:
            self.popup('Print Error', f"Ledger PDF Compilation Failed: {str(ex)}")
    
    def open_sept30_enrollment_strength_popup(self, instance=None):
        from datetime import datetime
        is_mob = (kivy_platform != 'win')
        now = datetime.today()
        curr_yr = now.year if now.month >= 4 else (now.year - 1)

        pl = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 18, spacing=dp(10))
        pl.add_widget(Label(text='Select Academic Session (As on 30 September):', color=(1, 1, 1, 1), bold=True, font_size=sp(13.5), size_hint_y=None, height=dp(26)))
        sp_yr = CustomSpinner(text=str(curr_yr), values=('2024', '2025', '2026', '2027', '2028', '2029', '2030'), size_hint_y=None, height=dp(42))
        pl.add_widget(sp_yr)

        b_row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44))
        btn_go = Button(text='PRINT 30 SEPT STRENGTH PDF', background_normal='', background_color=(0.48, 0.12, 0.12, 1), bold=True, font_size=sp(12))
        btn_cn = Button(text='CANCEL', size_hint_x=0.35, background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12))
        b_row.add_widget(btn_go); b_row.add_widget(btn_cn)
        pl.add_widget(b_row)

        pop = Popup(title='Details of Strength of Students (30 Sept)', content=pl, size_hint=(0.92, 0.38) if is_mob else (0.46, 0.32), auto_dismiss=False, background='', background_color=(0.14, 0.14, 0.14, 0.98))
        btn_cn.bind(on_press=pop.dismiss)
        btn_go.bind(on_press=lambda x: [pop.dismiss(), self.generate_sept30_enrollment_strength_pdf(int(sp_yr.text.strip()))])
        pop.open()

    def generate_sept30_enrollment_strength_pdf(self, session_start_yr=2026):
        import os
        from datetime import datetime
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors

        if not os.path.exists(EXCEL_FILE):
            self.popup('Alert', 'Student Database (Student_Database.xlsx) not found!')
            return

        try:
            all_st = self._get_fast_excel_records(EXCEL_FILE)
            tc_srs = self._get_tc_issued_sr_set()
            cutoff_dt = datetime(session_start_yr, 9, 30)
            sess_start_dt = datetime(session_start_yr, 4, 1)
            sess_str = f"{session_start_yr}-{session_start_yr+1}"

            stats = {c: {k: 0 for k in ['tot_b','tot_g','sc_b','sc_g','obc_b','obc_g','gen_b','gen_g','new_b','new_g','cwsn_b','cwsn_g']} for c in range(1, 6)}

            for r in all_st:
                nm = str(r.get('NAME', '')).strip()
                if not nm or nm.lower() in ['nan', 'none']:
                    continue
                if not self._is_student_active_in_session(r, sess_str, tc_srs):
                    continue

                adm_raw = format_date_dd_mm_yyyy(r.get('ADMISSION DATE', ''))
                adm_dt = None
                if adm_raw and len(adm_raw.split('-')) == 3:
                    try:
                        d_p, m_p, y_p = map(int, adm_raw.split('-'))
                        adm_dt = datetime(y_p, m_p, d_p)
                        if adm_dt > cutoff_dt:
                            continue
                    except Exception:
                        pass

                c_digits = ''.join(filter(str.isdigit, str(r.get('CLASS', ''))))
                if not c_digits or int(c_digits[0]) not in stats:
                    continue
                c_num = int(c_digits[0])

                gen = str(r.get('GENDER', '')).strip().lower()
                is_girl = any(g in gen for g in ['girl', 'female', 'f'])
                sfx = 'g' if is_girl else 'b'

                stats[c_num][f'tot_{sfx}'] += 1

                cat = str(r.get('CATEGORY', '')).strip().upper()
                if 'SC' in cat or 'ST' in cat:
                    stats[c_num][f'sc_{sfx}'] += 1
                elif 'OBC' in cat or 'OTHER BACKWARD' in cat:
                    stats[c_num][f'obc_{sfx}'] += 1
                else:
                    stats[c_num][f'gen_{sfx}'] += 1

                if adm_dt and sess_start_dt <= adm_dt <= cutoff_dt:
                    stats[c_num][f'new_{sfx}'] += 1

                cwsn_v = str(r.get('CWSN (YES/NO)', r.get('CWSN', ''))).strip().upper()
                if cwsn_v in ['YES', 'Y', '1']:
                    stats[c_num][f'cwsn_{sfx}'] += 1

            out_pdf = f"Details_Of_Strength_30_Sept_{session_start_yr}.pdf"
            doc = SimpleDocTemplate(out_pdf, pagesize=landscape(A4), rightMargin=18, leftMargin=18, topMargin=22, bottomMargin=20)
            story = []

            MAROON = colors.HexColor("#6D2828")
            h1 = ParagraphStyle('S30H1', fontName='Helvetica-Bold', fontSize=16, leading=20, textColor=MAROON, alignment=1)
            h2 = ParagraphStyle('S30H2', fontName='Helvetica-Bold', fontSize=11, leading=15, textColor=colors.black, alignment=1)
            th = ParagraphStyle('S30TH', fontName='Helvetica-Bold', fontSize=8.5, leading=11, textColor=colors.black, alignment=1)
            td = ParagraphStyle('S30TD', fontName='Helvetica', fontSize=9.5, leading=12, textColor=colors.black, alignment=1)
            tdb = ParagraphStyle('S30TDB', fontName='Helvetica-Bold', fontSize=10, leading=13, textColor=colors.black, alignment=1)

            story.append(Paragraph("<b>DETAILS OF STRENGTH OF STUDENTS</b>", h1))
            story.append(Paragraph(f"<b>DATE:- &nbsp;&nbsp; 30/09/{session_start_yr} &nbsp;&nbsp;&nbsp;&nbsp; SCHOOL:- &nbsp; Primary School Panauta</b>", h2))
            story.append(Paragraph("<b>U-DISE CODE:- &nbsp; 09191204201 &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; BLOCK:- &nbsp; Wazirganj &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; DISTRICT:- &nbsp; Budaun</b>", h2))
            story.append(Spacer(1, 10))

            r1 = [
                Paragraph("<b>Class</b>", th),
                Paragraph("<b>Total Registered<br/>Students</b>", th), "", "",
                Paragraph("<b>Schedule Caste</b>", th), "", "",
                Paragraph("<b>Other Backward<br/>Caste</b>", th), "", "",
                Paragraph("<b>General Caste</b>", th), "", "",
                Paragraph("<b>New Enrollment</b>", th), "", "",
                Paragraph("<b>CWSN</b>", th), "", ""
            ]
            r2 = [Paragraph("", th)] + [Paragraph(f"<b>{x}</b>", th) for _ in range(6) for x in ("Boys", "Girls", "Total")]
            t_rows = [r1, r2]

            grand = {k: 0 for k in ['tot_b','tot_g','sc_b','sc_g','obc_b','obc_g','gen_b','gen_g','new_b','new_g','cwsn_b','cwsn_g']}
            for c_i in range(1, 6):
                d = stats[c_i]
                for k in grand:
                    grand[k] += d[k]
                t_rows.append([
                    Paragraph(f"<b>{c_i}</b>", tdb),
                    Paragraph(str(d['tot_b']), td), Paragraph(str(d['tot_g']), td), Paragraph(f"<b>{d['tot_b']+d['tot_g']}</b>", tdb),
                    Paragraph(str(d['sc_b']), td), Paragraph(str(d['sc_g']), td), Paragraph(f"<b>{d['sc_b']+d['sc_g']}</b>", tdb),
                    Paragraph(str(d['obc_b']), td), Paragraph(str(d['obc_g']), td), Paragraph(f"<b>{d['obc_b']+d['obc_g']}</b>", tdb),
                    Paragraph(str(d['gen_b']), td), Paragraph(str(d['gen_g']), td), Paragraph(f"<b>{d['gen_b']+d['gen_g']}</b>", tdb),
                    Paragraph(str(d['new_b']), td), Paragraph(str(d['new_g']), td), Paragraph(f"<b>{d['new_b']+d['new_g']}</b>", tdb),
                    Paragraph(str(d['cwsn_b']), td), Paragraph(str(d['cwsn_g']), td), Paragraph(f"<b>{d['cwsn_b']+d['cwsn_g']}</b>", tdb),
                ])

            t_rows.append([
                Paragraph("<b>Total</b>", tdb),
                Paragraph(f"<b>{grand['tot_b']}</b>", tdb), Paragraph(f"<b>{grand['tot_g']}</b>", tdb), Paragraph(f"<b>{grand['tot_b']+grand['tot_g']}</b>", tdb),
                Paragraph(f"<b>{grand['sc_b']}</b>", tdb), Paragraph(f"<b>{grand['sc_g']}</b>", tdb), Paragraph(f"<b>{grand['sc_b']+grand['sc_g']}</b>", tdb),
                Paragraph(f"<b>{grand['obc_b']}</b>", tdb), Paragraph(f"<b>{grand['obc_g']}</b>", tdb), Paragraph(f"<b>{grand['obc_b']+grand['obc_g']}</b>", tdb),
                Paragraph(f"<b>{grand['gen_b']}</b>", tdb), Paragraph(f"<b>{grand['gen_g']}</b>", tdb), Paragraph(f"<b>{grand['gen_b']+grand['gen_g']}</b>", tdb),
                Paragraph(f"<b>{grand['new_b']}</b>", tdb), Paragraph(f"<b>{grand['new_g']}</b>", tdb), Paragraph(f"<b>{grand['new_b']+grand['new_g']}</b>", tdb),
                Paragraph(f"<b>{grand['cwsn_b']}</b>", tdb), Paragraph(f"<b>{grand['cwsn_g']}</b>", tdb), Paragraph(f"<b>{grand['cwsn_b']+grand['cwsn_g']}</b>", tdb),
            ])

            col_w = [48] + [41.5] * 18
            tbl = Table(t_rows, colWidths=col_w)
            tbl.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 1.1, colors.black),
                ('BOX', (0,0), (-1,-1), 1.6, colors.black),
                ('SPAN', (0,0), (0,1)),
                ('SPAN', (1,0), (3,0)), ('SPAN', (4,0), (6,0)), ('SPAN', (7,0), (9,0)),
                ('SPAN', (10,0), (12,0)), ('SPAN', (13,0), (15,0)), ('SPAN', (16,0), (18,0)),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('TOPPADDING', (0,0), (-1,-1), 5),
                ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ]))
            story.append(tbl)
            story.append(Spacer(1, 14))

            non_bpl_boys = max(0, grand['tot_b'] - grand['sc_b'])
            sub_tbl = Table([
                [Paragraph("<b>Total<br/>Girls</b>", th), Paragraph("<b>SC<br/>Boys</b>", th), Paragraph("<b>BPL<br/>Boys</b>", th), Paragraph("<b>Non-<br/>BPL<br/>Boys</b>", th)],
                [Paragraph(f"<b>{grand['tot_g']}</b>", tdb), Paragraph(f"<b>{grand['sc_b']}</b>", tdb), Paragraph(f"<b>{non_bpl_boys}</b>", tdb), Paragraph(f"<b>{grand['sc_b']}</b>", tdb)]
            ], colWidths=[45, 45, 45, 45])
            sub_tbl.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 1.1, colors.black),
                ('BOX', (0,0), (-1,-1), 1.5, colors.black),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('TOPPADDING', (0,0), (-1,-1), 4),
                ('BOTTOMPADDING', (0,0), (-1,-1), 4)
            ]))
            story.append(sub_tbl)

            doc.build(story)
            self.popup('30 Sept Strength Ready', f"✅ 30 September Enrollment Strength PDF Generated!\nSaved: {out_pdf}")
            open_file_cross_platform(out_pdf)
        except Exception as e:
            self.popup('Print Error', str(e))
    
    def generate_top3_attendance_certificates_pdf(self):
        import os
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.platypus import SimpleDocTemplate, TableStyle, Table, Paragraph, Spacer, PageBreak
        from reportlab.lib import colors

        sel_class = self.att_class_spinner.text.strip()
        sel_month = self.att_month_spinner.text.strip()
        sel_year = self.att_year_spinner.text.strip()
        target_period = f"{sel_month}-{sel_year}".lower()

        if not os.path.exists(ATTENDANCE_FILE) or not os.path.exists(EXCEL_FILE):
            self.popup('Alert', 'Attendance or Student Database not found!')
            return

        temp_cert_pngs = []
        try:
            st_map = {}
            for r in self._get_fast_excel_records(EXCEL_FILE):
                sr_k = str(r.get('SR NO', '')).strip().split('.')[0].strip()
                if sr_k:
                    st_map[sr_k] = {
                        'name': str(r.get('NAME', '')).strip().upper(),
                        'father': str(r.get("FATHER'S NAME", '')).strip().upper(),
                        'gender': str(r.get('GENDER', '')).strip().lower()
                    }

            df_att = pd.read_excel(ATTENDANCE_FILE, dtype=str)
            candidates = []
            for _, ra in df_att.iterrows():
                if str(ra.get('Class', '')).strip().lower() == sel_class.lower() and str(ra.get('Month-Year', '')).strip().lower() == target_period:
                    sr_c = str(ra.get('SR NO', '')).strip().split('.')[0].strip()
                    w_d = float(str(ra.get('Month Working Days', 0)).strip() or 0)
                    p_d = float(str(ra.get('Month Presents', 0)).strip() or 0)
                    if w_d > 0 and p_d > 0:
                        pct = round((p_d / w_d) * 100.0, 2)
                        info = st_map.get(sr_c, {'name': str(ra.get('NAME', '')).strip().upper(), 'father': '', 'gender': 'boy'})
                        candidates.append({
                            'sr': sr_c, 'name': info['name'], 'father': info['father'],
                            'gender': info['gender'], 'present': int(p_d), 'working': int(w_d), 'pct': pct
                        })

            if not candidates:
                self.popup('No Data', f'No attendance records saved for {sel_class} ({sel_month}-{sel_year})!')
                return

            candidates.sort(key=lambda x: (-x['pct'], -x['present'], x['name']))
            top3 = candidates[:3]
            ranks_hi = ['प्रथम', 'द्वितीय', 'तृतीय']

            m_hi_map = {
                'January': 'जनवरी', 'February': 'फ़रवरी', 'March': 'मार्च', 'April': 'अप्रैल',
                'May': 'मई', 'June': 'जून', 'July': 'जुलाई', 'August': 'अगस्त',
                'September': 'सितंबर', 'October': 'अक्टूबर', 'November': 'नवंबर', 'December': 'दिसंबर'
            }
            m_hi = m_hi_map.get(sel_month, sel_month)
            y_int = int(sel_year)
            sess_yr = f"{y_int}-{y_int+1}" if sel_month in ('April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December') else f"{y_int-1}-{y_int}"
            cls_num = ''.join(filter(str.isdigit, sel_class)) or sel_class

            out_pdf = f"Top3_Attendance_Certificates_{sel_class.replace(' ', '_')}_{sel_month}_{sel_year}.pdf"
            doc = SimpleDocTemplate(out_pdf, pagesize=landscape(A4), rightMargin=42, leftMargin=42, topMargin=38, bottomMargin=32)
            story = []

            for idx_t, st in enumerate(top3):
                rank_word = ranks_hi[idx_t]
                is_girl = any(g in st['gender'] for g in ['girl', 'female', 'f'])
                salutation = "कुमारी" if is_girl else "मास्टर"
                child_rel = "पुत्री" if is_girl else "पुत्र"

                story.append(Spacer(1, 14))
                story.append(render_hindi_pdf("प्राथमिक विद्यालय पनौटा", font_px=56, color_rgba=(0.04, 0.21, 0.39, 1), is_bold=True, align_mode='CENTER', max_w_pt=600, cleanup_list=temp_cert_pngs))
                story.append(Spacer(1, 4))
                story.append(render_hindi_pdf("वज़ीरगंज, बदायूँ", font_px=42, color_rgba=(0.04, 0.21, 0.39, 1), is_bold=True, align_mode='CENTER', max_w_pt=450, cleanup_list=temp_cert_pngs))
                story.append(Spacer(1, 10))
                story.append(render_hindi_pdf(f"सत्र - {sess_yr}  (माह : {m_hi} {sel_year})", font_px=32, color_rgba=(0.1, 0.35, 0.68, 1), is_bold=True, align_mode='CENTER', max_w_pt=520, cleanup_list=temp_cert_pngs))
                story.append(Spacer(1, 8))
                story.append(render_hindi_pdf("प्रमाण पत्र", font_px=34, color_rgba=(0.78, 0.22, 0.04, 1), is_bold=True, align_mode='CENTER', max_w_pt=300, cleanup_list=temp_cert_pngs))
                story.append(Spacer(1, 16))

                line1 = f"प्रमाणित किया जाता है कि {salutation} {st['name']}  {child_rel} श्री {st['father']}"
                line2 = f"ने कक्षा - {cls_num} में {st['pct']:.1f}% ({st['present']}/{st['working']} दिवस) उपस्थिति के साथ {rank_word} स्थान प्राप्त किया।"
                line3 = "विद्यालय इनके उज्ज्वल भविष्य की कामना करता है।"

                story.append(render_hindi_pdf(line1, font_px=27, color_rgba=(0.15, 0.15, 0.15, 1), is_bold=True, align_mode='CENTER', max_w_pt=720, cleanup_list=temp_cert_pngs))
                story.append(Spacer(1, 12))
                story.append(render_hindi_pdf(line2, font_px=27, color_rgba=(0.15, 0.15, 0.15, 1), is_bold=True, align_mode='CENTER', max_w_pt=730, cleanup_list=temp_cert_pngs))
                story.append(Spacer(1, 14))
                story.append(render_hindi_pdf(line3, font_px=27, color_rgba=(0.02, 0.42, 0.18, 1), is_bold=True, align_mode='CENTER', max_w_pt=650, cleanup_list=temp_cert_pngs))
                story.append(Spacer(1, 58))

                t_sig = Table([[
                    render_hindi_pdf("दिनांक : .....................", font_px=25, color_rgba=(0.75, 0.08, 0.08, 1), is_bold=True, align_mode='LEFT', max_w_pt=220, cleanup_list=temp_cert_pngs),
                    render_hindi_pdf("कक्षाध्यापक हस्ताक्षर", font_px=25, color_rgba=(0.75, 0.08, 0.08, 1), is_bold=True, align_mode='CENTER', max_w_pt=220, cleanup_list=temp_cert_pngs),
                    render_hindi_pdf("प्रधानाध्यापक हस्ताक्षर", font_px=25, color_rgba=(0.75, 0.08, 0.08, 1), is_bold=True, align_mode='RIGHT', max_w_pt=220, cleanup_list=temp_cert_pngs)
                ]], colWidths=[245, 255, 255])
                t_sig.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'BOTTOM')]))
                story.append(t_sig)

                if idx_t < len(top3) - 1:
                    story.append(PageBreak())

            def _draw_tricolor_cert_bg(canvas, document):
                canvas.saveState()
                w, h = landscape(A4)
                canvas.setStrokeColor(colors.HexColor("#FF671F"))
                canvas.setLineWidth(5)
                canvas.rect(18, 18, w - 36, h - 36)

                canvas.setStrokeColor(colors.HexColor("#046A38"))
                canvas.setLineWidth(3)
                canvas.rect(25, 25, w - 50, h - 50)

                canvas.setStrokeColor(colors.HexColor("#06038D"))
                canvas.setLineWidth(1.2)
                canvas.rect(30, 30, w - 60, h - 60)

                if os.path.exists(get_exe_safe_path("basic.png")):
                    canvas.drawImage(get_exe_safe_path("basic.png"), 48, h - 135, width=78, height=74, mask='auto')
                logo_p = get_exe_safe_path("logo.png")
                if os.path.exists(logo_p):
                    canvas.drawImage(logo_p, w - 126, h - 135, width=78, height=74, mask='auto')
                    canvas.saveState()
                    canvas.setFillAlpha(0.08)
                    canvas.drawImage(logo_p, (w - 310) / 2.0, (h - 310) / 2.0 - 15, width=310, height=310, mask='auto')
                    canvas.restoreState()
                canvas.restoreState()

            doc.build(story, onFirstPage=_draw_tricolor_cert_bg, onLaterPages=_draw_tricolor_cert_bg)
            self.popup('Certificates Ready', f"🏆 Top {len(top3)} Attendance Certificates Generated!\nClass: {sel_class} ({sel_month} {sel_year})\nSaved: {out_pdf}")
            open_file_cross_platform(out_pdf)
        except Exception as e:
            self.popup('Certificate Error', str(e))
        finally:
            for tp in temp_cert_pngs:
                try:
                    if os.path.exists(tp):
                        os.remove(tp)
                except Exception:
                    pass
   
    def load_photo_gallery_view(self):
        self.content_area.clear_widgets()
        self.current_view = 'photo_gallery'
        is_mob = (kivy_platform != 'win')
        GALLERY_DIR = 'School_Photo_Gallery'
        GALLERY_DB = 'Photo_Gallery_Database.xlsx'
        os.makedirs(GALLERY_DIR, exist_ok=True)

        # 1. साफ़ बैकग्राउंड लॉक करें ताकि स्क्रीन काली न हो
        with self.content_area.canvas.before:
            Color(0.95, 0.96, 0.98, 1)
            self.gal_main_bg = Rectangle(size=self.content_area.size, pos=self.content_area.pos)
        self.content_area.bind(
            size=lambda ins, val: setattr(self.gal_main_bg, 'size', ins.size),
            pos=lambda ins, val: setattr(self.gal_main_bg, 'pos', ins.pos)
        )

        # 2. हेडर बार (background_normal='' के साथ ताकि बटन्स कभी काले न पड़ें)
        hdr = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48) if is_mob else 46, spacing=dp(8), padding=dp(6))
        with hdr.canvas.before:
            Color(0.88, 0.93, 0.98, 1)
            hdr.bg_rect = Rectangle(size=hdr.size, pos=hdr.pos)
        hdr.bind(
            size=lambda ins, val: setattr(hdr.bg_rect, 'size', ins.size),
            pos=lambda ins, val: setattr(hdr.bg_rect, 'pos', ins.pos)
        )

        lbl_gal_title = Label(
            text='SCHOOL PHOTO GALLERY',
            font_size=sp(14) if is_mob else 18,
            bold=True,
            color=(0.05, 0.25, 0.45, 1),
            halign='left',
            valign='middle'
        )
        lbl_gal_title.bind(size=lbl_gal_title.setter('text_size'))
        hdr.add_widget(lbl_gal_title)

        btn_cam = Button(
            text='CAMERA',
            size_hint_x=None,
            width=dp(82),
            background_normal='',
            background_color=(0.05, 0.45, 0.7, 1),
            bold=True,
            font_size=sp(12)
        )
        btn_gal = Button(
            text='BROWSE GALLERY',
            size_hint_x=None,
            width=dp(135),
            background_normal='',
            background_color=(0.05, 0.55, 0.25, 1),
            bold=True,
            font_size=sp(11.5)
        )
        hdr.add_widget(btn_cam)
        hdr.add_widget(btn_gal)
        self.content_area.add_widget(hdr)

        def _save_multiple_gallery_photos(src_list):
            if not src_list:
                return
            if isinstance(src_list, str):
                src_list = [src_list]

            valid_srcs = [p for p in src_list if p and os.path.exists(p)]
            if not valid_srcs:
                return

            pl = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(8))
            pl.add_widget(Label(
                text=f'Selected {len(valid_srcs)} Photo(s)!\nEnter Event Name / Title:',
                bold=True,
                color=(1, 1, 1, 1),
                font_size=sp(13.5),
                halign='center'
            ))
            cap_in = CustomText(hint_text='e.g. Annual Function 2026', multiline=False, size_hint_y=None, height=dp(42))
            pl.add_widget(cap_in)

            b_row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(42))
            btn_ok = Button(text=f'SAVE ALL ({len(valid_srcs)})', background_normal='', background_color=(0.05, 0.55, 0.25, 1), bold=True)
            btn_cn = Button(text='CANCEL', background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True)
            b_row.add_widget(btn_ok); b_row.add_widget(btn_cn)
            pl.add_widget(b_row)

            pop = Popup(
                title='Event Photo Upload',
                content=pl,
                size_hint=(0.92, 0.42) if is_mob else (0.48, 0.38),
                auto_dismiss=False,
                background='',
                background_color=(0.14, 0.14, 0.14, 0.98)
            )
            btn_cn.bind(on_press=pop.dismiss)

            def _commit_gal(x):
                import random
                title_t = cap_in.text.strip().upper() or 'SCHOOL EVENT'
                today_d = datetime.now().strftime('%d-%m-%Y')
                new_rows = []

                for idx_p, s_fp in enumerate(valid_srcs, start=1):
                    fname = f"Gallery_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{idx_p}_{random.randint(100,999)}.jpg"
                    dest_p = os.path.abspath(os.path.join(GALLERY_DIR, fname))
                    comp_p = compress_image_under_30kb(s_fp, dest_p, max_kb=28)
                    new_rows.append({'Date': today_d, 'Title': title_t, 'Path': comp_p})

                df_n = pd.DataFrame(new_rows)
                if not os.path.exists(GALLERY_DB):
                    df_n.to_excel(GALLERY_DB, index=False)
                else:
                    pd.concat([pd.read_excel(GALLERY_DB, dtype=str), df_n], ignore_index=True).to_excel(GALLERY_DB, index=False)

                pop.dismiss()
                self.popup('Saved', f"{len(new_rows)} Photo(s) added under '{title_t}'!")
                self.load_photo_gallery_view()

            btn_ok.bind(on_press=_commit_gal)
            pop.open()
        def _cam_gal(x):
            import random
            tmp_p = os.path.abspath(os.path.join(GALLERY_DIR, f"tmp_{random.randint(1000,9999)}.jpg"))
            if kivy_platform == 'win':
                select_multiple_images_cross_platform("Select Event Photos", _save_multiple_gallery_photos)
            else:
                capture_mobile_camera_safe(tmp_p, lambda fp: _save_multiple_gallery_photos([fp]), self.popup)

        def _open_multi_gallery_picker(instance):
            try:
                select_multiple_images_cross_platform("Select Multiple Photos", _save_multiple_gallery_photos)
            except Exception as err:
                self.popup('Gallery Error', f'Gallery open nahi ho payi: {str(err)}')

        btn_cam.bind(on_press=_cam_gal)
        btn_gal.bind(on_press=_open_multi_gallery_picker)

        sc = ScrollView(do_scroll_x=False, do_scroll_y=True)
        grid = GridLayout(cols=2 if is_mob else 4, spacing=dp(10), padding=dp(8), size_hint_y=None)
        grid.bind(minimum_height=grid.setter('height'))
        sc.add_widget(grid)
        self.content_area.add_widget(sc)

        # 3. फ़ोटो कार्ड्स को 0.08 सेकंड बाद लोड करें ताकि GPU टेक्सचर और हेडर बटन्स काले न पड़ें
        def _populate_gallery_cards(dt):
            if self.current_view != 'photo_gallery':
                return
            try:
                from kivy.cache import Cache
                Cache.remove('kv.image')
                Cache.remove('kv.texture')
            except Exception:
                pass

            from kivy.uix.behaviors import ButtonBehavior
            class GalImg(ButtonBehavior, Image):
                pass

            def _zoom_gal_img(p, t):
                box = BoxLayout(orientation='vertical', padding=10, spacing=10)
                box.add_widget(Image(source=p, allow_stretch=True, keep_ratio=True, size_hint=(1, 0.88)))
                bc = Button(text='CLOSE', size_hint=(1, 0.12), background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True)
                box.add_widget(bc)
                pp = Popup(title=t, content=box, size_hint=(0.94, 0.82) if is_mob else (0.8, 0.82))
                bc.bind(on_press=pp.dismiss)
                pp.open()

            items = []
            if os.path.exists(GALLERY_DB):
                try:
                    df_g = pd.read_excel(GALLERY_DB, dtype=str)
                    items = [dict(r) for _, r in df_g.iterrows()]
                except Exception:
                    pass

            if not items:
                grid.add_widget(Label(text='No photos uploaded yet. Tap CAMERA or BROWSE GALLERY above.', color=(0.2, 0.2, 0.2, 1), size_hint_y=None, height=dp(60)))
                return

            for it in list(reversed(items))[:30]:
                p_img = resolve_local_photo_path(it.get('Path', ''), 'School_Photo_Gallery')
                t_img = str(it.get('Title', 'PHOTO')).strip()
                d_img = str(it.get('Date', '')).strip()
                if os.path.exists(p_img):
                    card = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(175), padding=4, spacing=3)
                    with card.canvas.before:
                        Color(1, 1, 1, 1)
                        card.bg = Rectangle(size=card.size, pos=card.pos)
                    card.bind(size=lambda ins, val: setattr(ins.bg, 'size', ins.size), pos=lambda ins, val: setattr(ins.bg, 'pos', ins.pos))
                    im = GalImg(source=p_img, allow_stretch=True, keep_ratio=False, size_hint=(1, 0.76), nocache=True)
                    im.bind(on_release=lambda x, fp=p_img, ft=t_img: _zoom_gal_img(fp, ft))
                    card.add_widget(im)
                    lbl_t = Label(text=f"{t_img}\n({d_img})", color=(0, 0.2, 0.4, 1), font_size=sp(11), bold=True, halign='center', size_hint=(1, 0.24))
                    lbl_t.bind(size=lbl_t.setter('text_size'))
                    card.add_widget(lbl_t)
                    grid.add_widget(card)

        Clock.schedule_once(_populate_gallery_cards, 0.08)

    # 🔄 ☁️ [REAL-TIME AUTO CLOUD SYNC ENGINE]: बिना बटन दबाए 2-Way Live Sync
    def _get_saved_drive_url(self):
        cfg_p = os.path.join(DATA_DIR, 'Drive_Sync_Config.txt')
        if os.path.exists(cfg_p):
            try:
                with open(cfg_p, 'r', encoding='utf-8') as f:
                    u = f.read().strip()
                    if u.startswith('http'):
                        return u
            except Exception:
                pass
        return ""

    def _post_drive_json(self, target_url, payload_dict, timeout_sec=60):
        import json, ssl, urllib.request
        ctx = ssl._create_unverified_context()
        raw_bytes = json.dumps(payload_dict).encode('utf-8')
        req = urllib.request.Request(
            target_url,
            data=raw_bytes,
            headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'},
            method='POST'
        )
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=timeout_sec) as resp:
                return json.loads(resp.read().decode('utf-8'))
        except urllib.error.HTTPError as he:
            if he.code in (301, 302, 303, 307, 308) and he.headers.get('Location'):
                with urllib.request.urlopen(he.headers.get('Location'), context=ctx, timeout=timeout_sec) as r2:
                    return json.loads(r2.read().decode('utf-8'))
            raise

    def trigger_silent_auto_push_to_drive(self):
        url = self._get_saved_drive_url()
        if not url or getattr(self, '_drive_sync_busy', False):
            return

        def _bg_silent_push():
            self._drive_sync_busy = True
            try:
                import base64
                db_files = [
                    'Student_Database.xlsx', 'Marks_Database.xlsx', 'Attendance_Database.xlsx',
                    'DBT_Database.xlsx', 'MDM_Database.xlsx', 'MDM_Account_Database.xlsx',
                    'MDM_Ration_Stock_Database.xlsx', 'Staff_Database.xlsx', 'SMC_Members_Database.xlsx',
                    'Cook_Members_Database.xlsx', 'School_Grant_Database.xlsx', 'TC_Database.xlsx',
                    'Bulletin_Database.xlsx', 'Users_Database.xlsx', 'Photo_Gallery_Database.xlsx'
                ]
                # केवल वे Excel फ़ाइलें भेजें जो पिछले 2 मिनट में अपडेट हुई हैं (ताकि अपलोड 1-2 सेकंड में हो जाए)
                now_ts = time.time() if 'time' in globals() else __import__('time').time()
                changed_payload = {}
                for f in db_files:
                    if os.path.exists(f):
                        if (now_ts - os.path.getmtime(f)) <= 120:
                            with open(f, 'rb') as fp:
                                changed_payload[f] = base64.b64encode(fp.read()).decode('utf-8')

                # हाल ही में जोड़ी/अपडेट की गई फ़ोटो (पिछले 2 मिनट की) भी भेजें
                photo_dirs = ['student_photos', 'staff_photos', 'SMC_Photos', 'Cook_Photos', 'User_Photos', 'School_Photo_Gallery', 'Bulletin_Uploads']
                for p_dir in photo_dirs:
                    if os.path.exists(p_dir):
                        for img_fn in os.listdir(p_dir):
                            full_p = os.path.join(p_dir, img_fn)
                            if os.path.isfile(full_p) and (now_ts - os.path.getmtime(full_p)) <= 120:
                                with open(full_p, 'rb') as fp:
                                    changed_payload[f"{p_dir}/{img_fn}"] = base64.b64encode(fp.read()).decode('utf-8')

                if changed_payload:
                    self._post_drive_json(url, {'action': 'upload', 'files': changed_payload}, timeout_sec=60)
                    self._last_drive_push_ts = __import__('time').time()
            except Exception as e:
                print("Silent Auto-Push Log:", str(e))
            finally:
                self._drive_sync_busy = False

        import threading
        threading.Thread(target=_bg_silent_push, daemon=True).start()

    def trigger_silent_auto_pull_from_drive(self, dt=None):
        url = self._get_saved_drive_url()
        if not url or getattr(self, '_drive_sync_busy', False):
            return
        # यदि अभी-अभी इसी फोन से अपलोड हुआ है तो 10 सेकंड रुकें
        now_t = __import__('time').time()
        if (now_t - getattr(self, '_last_drive_push_ts', 0)) < 10:
            return

        def _bg_silent_pull():
            self._drive_sync_busy = True
            try:
                import base64
                resp = self._post_drive_json(url, {'action': 'download'}, timeout_sec=60)
                files_map = resp.get('files', {}) if isinstance(resp, dict) else {}
                any_file_changed = False

                for fname, b64_data in files_map.items():
                    clean_fn = str(fname).replace('\\', '/')
                    if '/' in clean_fn:
                        sub_dir, base_fn = clean_fn.rsplit('/', 1)
                        os.makedirs(sub_dir, exist_ok=True)
                        target_save = os.path.join(sub_dir, base_fn)
                    else:
                        target_save = clean_fn

                    new_bytes = base64.b64decode(b64_data)
                    # केवल तभी लिखें जब फ़ाइल नई हो या उसका आकार/कंटेंट बदला हो
                    write_needed = True
                    if os.path.exists(target_save):
                        try:
                            with open(target_save, 'rb') as f_old:
                                if f_old.read() == new_bytes:
                                    write_needed = False
                        except Exception:
                            pass

                    if write_needed:
                        with open(target_save, 'wb') as fp:
                            fp.write(new_bytes)
                        any_file_changed = True

                if any_file_changed:
                    def _refresh_ui_live(dt2):
                        if hasattr(self, '_excel_ram_cache'):
                            self._excel_ram_cache = {}
                        if hasattr(self, 'sync_all_to_public_download_folder'):
                            self.sync_all_to_public_download_folder(silent=True)
                        cv = getattr(self, 'current_view', '')
                        try:
                            if cv == 'welcome': self.show_welcome(force_reload=True)
                            elif cv == 'attendance': self.refresh_attendance_grid()
                            elif cv == 'height_weight': self.refresh_hw_grid()
                            elif cv == 'dbt': self.refresh_dbt_grid()
                            elif cv == 'mdm': self.switch_mdm_sub_view(getattr(self, 'current_mdm_sub_view_type', 'daily'))
                            elif cv == 'staff_registration': self.refresh_staff_list_grid()
                            elif cv == 'smc_details': self.refresh_smc_members_grid()
                            elif cv == 'cook_details': self.refresh_cook_members_grid()
                            elif cv == 'grant_details': self.load_grant_details_view()
                            elif cv == 'photo_gallery': self.load_photo_gallery_view()
                        except Exception:
                            pass
                    Clock.schedule_once(_refresh_ui_live, 0)
            except Exception as e:
                print("Silent Auto-Pull Log:", str(e))
            finally:
                self._drive_sync_busy = False

        import threading
        threading.Thread(target=_bg_silent_pull, daemon=True).start()
  

    def open_google_drive_sync_popup(self):
        is_mob = (kivy_platform != 'win')
        CFG_FILE = os.path.join(DATA_DIR, 'Drive_Sync_Config.txt')
        saved_url = ''
        if os.path.exists(CFG_FILE):
            try:
                with open(CFG_FILE, 'r', encoding='utf-8') as f_cfg:
                    saved_url = f_cfg.read().strip()
            except Exception:
                saved_url = ''

        pl = BoxLayout(orientation='vertical', padding=dp(14) if is_mob else 18, spacing=dp(10))
        lbl = Label(
            text='Centralized School Data Sync (Google Drive Web App URL):\nAll teachers using the same Drive URL share live school data.',
            color=(1, 1, 1, 1),
            font_size=sp(12.5) if is_mob else 13,
            size_hint_y=None,
            height=dp(55)
        )
        lbl.bind(size=lambda ins, val: setattr(ins, 'text_size', (ins.width - dp(8), None)))
        pl.add_widget(lbl)

        in_url = CustomText(
            text=saved_url,
            hint_text='Paste Google Apps Script Web App URL here...',
            multiline=False,
            size_hint_y=None,
            height=dp(44)
        )
        pl.add_widget(in_url)

        btn_push = Button(text='1. UPLOAD / BACKUP DATA TO GOOGLE DRIVE', background_color=(0.05, 0.55, 0.25, 1), bold=True, font_size=sp(13), size_hint_y=None, height=dp(44))
        btn_pull = Button(text='2. DOWNLOAD / SYNC DATA FROM GOOGLE DRIVE', background_color=(0.08, 0.42, 0.78, 1), bold=True, font_size=sp(13), size_hint_y=None, height=dp(44))
        btn_cls = Button(text='CLOSE', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(13), size_hint_y=None, height=dp(42))
        pl.add_widget(btn_push); pl.add_widget(btn_pull); pl.add_widget(btn_cls)

        pop = Popup(
            title='Google Drive Centralized Database Sync',
            content=pl,
            size_hint=(0.94, 0.65) if is_mob else (0.52, 0.55),
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_cls.bind(on_press=pop.dismiss)

        db_files = [
            'Student_Database.xlsx', 'Marks_Database.xlsx', 'Attendance_Database.xlsx',
            'DBT_Database.xlsx', 'MDM_Database.xlsx', 'MDM_Account_Database.xlsx',
            'MDM_Ration_Stock_Database.xlsx', 'Staff_Database.xlsx', 'SMC_Members_Database.xlsx',
            'Cook_Members_Database.xlsx', 'School_Grant_Database.xlsx', 'TC_Database.xlsx',
            'Bulletin_Database.xlsx', 'Users_Database.xlsx', 'Photo_Gallery_Database.xlsx'
        ]

        def _send_post_follow_redirect(target_url, data_dict):
            import json, ssl, urllib.request
            ctx = ssl._create_unverified_context()
            raw_bytes = json.dumps(data_dict).encode('utf-8')
            req = urllib.request.Request(
                target_url,
                data=raw_bytes,
                headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'},
                method='POST'
            )
            try:
                with urllib.request.urlopen(req, context=ctx, timeout=90) as resp:
                    return json.loads(resp.read().decode('utf-8'))
            except urllib.error.HTTPError as he:
                if he.code in (301, 302, 303, 307, 308) and he.headers.get('Location'):
                    with urllib.request.urlopen(he.headers.get('Location'), context=ctx, timeout=90) as r2:
                        return json.loads(r2.read().decode('utf-8'))
                raise

        def _push_drive(x):
            url = in_url.text.strip()
            if not url.startswith('http'):
                self.popup('URL Required', 'Please paste your valid Google Drive Apps Script Web App URL first!')
                return
            try:
                with open(CFG_FILE, 'w', encoding='utf-8') as f_w:
                    f_w.write(url)
            except Exception:
                pass

            btn_push.text = 'UPLOADING... PLEASE WAIT'
            btn_push.disabled = True

            def _bg_upload():
                try:
                    import base64
                    # बैच 1: सभी Excel (.xlsx) डेटाबेस फ़ाइलें एक साथ अपलोड करें
                    excel_payload = {}
                    for f in db_files:
                        if os.path.exists(f):
                            with open(f, 'rb') as fp:
                                excel_payload[f] = base64.b64encode(fp.read()).decode('utf-8')

                    total_uploaded = 0
                    if excel_payload:
                        Clock.schedule_once(lambda dt: setattr(btn_push, 'text', f'UPLOADING DATABASES ({len(excel_payload)})...'), 0)
                        _send_post_follow_redirect(url, {'action': 'upload', 'files': excel_payload})
                        total_uploaded += len(excel_payload)

                    # बैच 2: सभी फ़ोटो को 10-10 के छोटे बैच में अपलोड करें ताकि टाइम-आउट न हो
                    photo_items = []
                    photo_dirs = ['student_photos', 'staff_photos', 'Photos', 'Staff_Photos', 'SMC_Photos', 'Cook_Photos', 'User_Photos', 'School_Photo_Gallery', 'Bulletin_Uploads']
                    for p_dir in photo_dirs:
                        if os.path.exists(p_dir):
                            for img_fn in os.listdir(p_dir):
                                full_p = os.path.join(p_dir, img_fn)
                                if os.path.isfile(full_p):
                                    photo_items.append((f"{p_dir}/{img_fn}", full_p))

                    batch_size = 10
                    for idx_b in range(0, len(photo_items), batch_size):
                        chunk = photo_items[idx_b:idx_b + batch_size]
                        chunk_payload = {}
                        for key_name, f_path in chunk:
                            with open(f_path, 'rb') as fp:
                                chunk_payload[key_name] = base64.b64encode(fp.read()).decode('utf-8')

                        done_so_far = min(idx_b + batch_size, len(photo_items))
                        Clock.schedule_once(lambda dt, d=done_so_far, t=len(photo_items): setattr(btn_push, 'text', f'UPLOADING PHOTOS ({d}/{t})...'), 0)
                        _send_post_follow_redirect(url, {'action': 'upload', 'files': chunk_payload})
                        total_uploaded += len(chunk_payload)

                    def _ok_ui(dt):
                        if hasattr(self, 'sync_all_to_public_download_folder'):
                            self.sync_all_to_public_download_folder(silent=True)
                        btn_push.text = '1. UPLOAD / BACKUP DATA TO GOOGLE DRIVE'
                        btn_push.disabled = False
                        pop.dismiss()
                        self.popup('Drive Backup Complete', f"✅ {total_uploaded} Database & Photo files uploaded to Google Drive & Saved in Download Folder!")
                    Clock.schedule_once(_ok_ui, 0)
                except Exception as ex:
                    err_txt = str(ex)
                    def _err_ui(dt):
                        btn_push.text = '1. UPLOAD / BACKUP DATA TO GOOGLE DRIVE'
                        btn_push.disabled = False
                        self.popup('Sync Error', f'Drive Upload Failed: {err_txt}')
                    Clock.schedule_once(_err_ui, 0)

            import threading
            threading.Thread(target=_bg_upload, daemon=True).start()

        def _pull_drive(x):
            url = in_url.text.strip()
            if not url.startswith('http'):
                self.popup('URL Required', 'Please paste your valid Google Drive Apps Script Web App URL first!')
                return
            try:
                with open(CFG_FILE, 'w', encoding='utf-8') as f_w:
                    f_w.write(url)
            except Exception:
                pass

            btn_pull.text = 'DOWNLOADING... PLEASE WAIT'
            btn_pull.disabled = True

            def _bg_download():
                try:
                    import base64
                    resp = _send_post_follow_redirect(url, {'action': 'download'})
                    files_map = resp.get('files', {}) if isinstance(resp, dict) else {}
                    for fname, b64_data in files_map.items():
                        if '/' in fname:
                            sub_dir, base_fn = fname.split('/', 1)
                            os.makedirs(sub_dir, exist_ok=True)
                            target_save = os.path.join(sub_dir, base_fn)
                        else:
                            target_save = fname
                        with open(target_save, 'wb') as fp:
                            fp.write(base64.b64decode(b64_data))

                    def _ok_dl(dt):
                        if hasattr(self, '_excel_ram_cache'):
                            self._excel_ram_cache = {}
                        if hasattr(self, 'sync_all_to_public_download_folder'):
                            self.sync_all_to_public_download_folder(silent=True)

                        # डाउनलोड पूरा होते ही जो भी मॉड्यूल खुला हो, उसे तुरंत (Instantly) रिफ्रेश करें
                        cv = getattr(self, 'current_view', '')
                        try:
                            if cv == 'welcome':
                                self.show_welcome(force_reload=True)
                            elif cv == 'registration':
                                self.load_form()
                            elif cv == 'attendance':
                                self.refresh_attendance_grid()
                            elif cv == 'marks':
                                self.load_marks_entry_view()
                            elif cv == 'height_weight':
                                self.refresh_hw_grid()
                            elif cv == 'dbt':
                                self.refresh_dbt_grid()
                            elif cv == 'mdm':
                                sub_v = getattr(self, 'current_mdm_sub_view_type', 'daily')
                                self.switch_mdm_sub_view(sub_v)
                            elif cv == 'staff_registration':
                                self.refresh_staff_list_grid()
                            elif cv == 'smc_details':
                                self.refresh_smc_members_grid()
                            elif cv == 'cook_details':
                                self.refresh_cook_members_grid()
                            elif cv == 'grant_details':
                                self.load_grant_details_view()
                            elif cv == 'tc_module':
                                self.load_tc_view()
                            elif cv == 'photo_gallery':
                                self.load_photo_gallery_view()
                        except Exception as ref_err:
                            print("Instant View Refresh Log:", str(ref_err))

                        btn_pull.text = '2. DOWNLOAD / SYNC DATA FROM GOOGLE DRIVE'
                        btn_pull.disabled = False
                        pop.dismiss()
                        self.popup('Drive Sync Complete', f"✅ {len(files_map)} Database & Photo files synced from Google Drive & Saved in Download Folder!")
                    Clock.schedule_once(_ok_dl, 0)
                except Exception as ex:
                    err_txt = str(ex)
                    def _err_dl(dt):
                        btn_pull.text = '2. DOWNLOAD / SYNC DATA FROM GOOGLE DRIVE'
                        btn_pull.disabled = False
                        self.popup('Sync Error', f'Drive Download Failed: {err_txt}')
                    Clock.schedule_once(_err_dl, 0)

            import threading
            threading.Thread(target=_bg_download, daemon=True).start()

        btn_push.bind(on_press=_push_drive)
        btn_pull.bind(on_press=_pull_drive)
        pop.open()

    # 🚀 📲 [IN-APP LIVE APK UPDATER]: 1% से 100% लाइव डाउनलोड प्रतिशत और ऑटो-इंस्टॉल
    def open_app_update_popup(self):
        is_mob = (kivy_platform != 'win')
        UPD_CFG = os.path.join(DATA_DIR, 'App_Update_URL.txt')
        saved_apk_url = ''
        if os.path.exists(UPD_CFG):
            try:
                with open(UPD_CFG, 'r', encoding='utf-8') as f:
                    saved_apk_url = f.read().strip()
            except Exception:
                pass

        pl = BoxLayout(orientation='vertical', padding=dp(15) if is_mob else 18, spacing=dp(10))
        lbl_info = Label(
            text='Paste Direct APK Download Link (Google Drive / GitHub Release):\nApp will download with 1%-100% live progress & launch installer.',
            color=(1, 1, 1, 1),
            font_size=sp(12.5) if is_mob else 13,
            size_hint_y=None,
            height=dp(50),
            halign='left'
        )
        lbl_info.bind(size=lbl_info.setter('text_size'))
        pl.add_widget(lbl_info)

        in_apk_url = CustomText(
            text=saved_apk_url,
            hint_text='Paste Direct .apk Link here...',
            multiline=False,
            size_hint_y=None,
            height=dp(42)
        )
        pl.add_widget(in_apk_url)

        from kivy.uix.progressbar import ProgressBar
        pbar_upd = ProgressBar(max=100, value=0, size_hint_y=None, height=dp(18))
        pl.add_widget(pbar_upd)

        lbl_pct = Label(
            text='Ready to Download: 0%',
            color=(0.4, 1, 0.5, 1),
            bold=True,
            font_size=sp(14) if is_mob else 14,
            size_hint_y=None,
            height=dp(28)
        )
        pl.add_widget(lbl_pct)

        row_btns = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44))
        btn_dl_upd = Button(text='DOWNLOAD & INSTALL UPDATE', background_normal='', background_color=(0.05, 0.58, 0.25, 1), bold=True, font_size=sp(12))
        btn_cls = Button(text='CLOSE', size_hint_x=0.38, background_normal='', background_color=(0.75, 0.15, 0.15, 1), bold=True, font_size=sp(12))
        row_btns.add_widget(btn_dl_upd)
        row_btns.add_widget(btn_cls)
        pl.add_widget(row_btns)

        pop = Popup(
            title='School ERP App Updater (1% - 100% Live)',
            content=pl,
            size_hint=(0.94, 0.58) if is_mob else (0.52, 0.48),
            auto_dismiss=False,
            background='',
            background_color=(0.14, 0.14, 0.14, 0.98)
        )
        btn_cls.bind(on_press=pop.dismiss)

        def _convert_gdrive_to_direct(u):
            if 'drive.google' in u and '/d/' in u:
                try:
                    fid = u.split('/d/')[1].split('/')[0]
                    return f"https://google.com{fid}&export=download&confirm=t"
                except Exception:
                    pass
            return u

        def _start_apk_download(x):
            raw_u = in_apk_url.text.strip()
            if not raw_u.startswith('http'):
                self.popup('Link Required', 'Please paste a valid APK download URL first!')
                return
            try:
                with open(UPD_CFG, 'w', encoding='utf-8') as fw:
                    fw.write(raw_u)
            except Exception:
                pass

            dl_url = _convert_gdrive_to_direct(raw_u)
            btn_dl_upd.disabled = True
            lbl_pct.text = 'Connecting to server... 0%'

            def _bg_dl_apk():
                try:
                    import ssl, urllib.request
                    ctx = ssl._create_unverified_context()
                    req = urllib.request.Request(dl_url, headers={'User-Agent': 'Mozilla/5.0'})
                    target_dir = PUBLIC_EXPORT_DIR if kivy_platform == 'android' else DATA_DIR
                    os.makedirs(target_dir, exist_ok=True)
                    out_apk = os.path.join(target_dir, 'Primary_School_Panauta_Update.apk')

                    with urllib.request.urlopen(req, context=ctx, timeout=120) as resp:
                        total_bytes = int(resp.headers.get('Content-Length', 0) or 0)
                        downloaded = 0
                        chunk_sz = 32768
                        with open(out_apk, 'wb') as f_out:
                            while True:
                                chunk = resp.read(chunk_sz)
                                if not chunk:
                                    break
                                f_out.write(chunk)
                                downloaded += len(chunk)
                                if total_bytes > 0:
                                    pct_now = min(100, int((downloaded * 100) / total_bytes))
                                    mb_done = downloaded / (1024 * 1024)
                                    mb_tot = total_bytes / (1024 * 1024)
                                    Clock.schedule_once(lambda dt, p=pct_now, d=mb_done, t=mb_tot: [
                                        setattr(pbar_upd, 'value', p),
                                        setattr(lbl_pct, 'text', f'Downloading Update: {p}%  ({d:.1f} / {t:.1f} MB)')
                                    ], 0)
                                else:
                                    mb_done = downloaded / (1024 * 1024)
                                    Clock.schedule_once(lambda dt, d=mb_done: setattr(lbl_pct, 'text', f'Downloading... {d:.1f} MB'), 0)

                    def _on_dl_finished(dt):
                        pbar_upd.value = 100
                        lbl_pct.text = 'Download Complete: 100%! Launching Installer...'
                        btn_dl_upd.disabled = False
                        pop.dismiss()
                        if kivy_platform == 'android':
                            open_file_cross_platform(out_apk)
                        else:
                            self.popup('Update Downloaded', f'Update file saved at:\n{out_apk}')

                    Clock.schedule_once(_on_dl_finished, 0)
                except Exception as ex:
                    err_m = str(ex)
                    Clock.schedule_once(lambda dt: [
                        setattr(btn_dl_upd, 'disabled', False),
                        setattr(lbl_pct, 'text', 'Download Failed!'),
                        self.popup('Update Error', f'Could not download update:\n{err_m}')
                    ], 0)

            import threading
            threading.Thread(target=_bg_dl_apk, daemon=True).start()

        btn_dl_upd.bind(on_press=_start_apk_download)
        pop.open()

class SplashLoadingScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        is_mob = (kivy_platform != 'win')
        root = BoxLayout(orientation='vertical', padding=dp(24) if is_mob else 40, spacing=dp(16) if is_mob else 20)
        with root.canvas.before:
            Color(0.01, 0.28, 0.12, 1)
            self.bg_rect = Rectangle(size=Window.size, pos=root.pos)
        root.bind(size=lambda ins, val: setattr(self.bg_rect, 'size', ins.size), pos=lambda ins, val: setattr(self.bg_rect, 'pos', ins.pos))

        root.add_widget(BoxLayout(size_hint_y=0.14))

        logo_p = get_exe_safe_path('logo.png')
        if os.path.exists(logo_p):
            root.add_widget(Image(source=logo_p, size_hint=(None, None), size=(dp(175), dp(175)) if is_mob else (175, 175), pos_hint={'center_x': 0.5}))

        lbl_title = Label(text='PRIMARY SCHOOL PANAUTA', font_size=sp(22) if is_mob else 28, bold=True, color=(1, 0.9, 0, 1), size_hint_y=None, height=dp(36) if is_mob else 40, halign='center')
        lbl_sub = Label(text='UDISE: 09191204201  |  Wazirganj, Budaun', font_size=sp(14) if is_mob else 16, bold=True, color=(0.9, 1, 0.9, 1), size_hint_y=None, height=dp(26) if is_mob else 30, halign='center')
        root.add_widget(lbl_title)
        root.add_widget(lbl_sub)

        boxes_row = BoxLayout(orientation='horizontal', spacing=dp(10) if is_mob else 12, size_hint=(None, None), size=(dp(190), dp(28)) if is_mob else (220, 32), pos_hint={'center_x': 0.5})
        self.load_boxes = []
        for _ in range(5):
            b = Button(text='', disabled=True, background_disabled_normal='', background_color=(0.15, 0.55, 0.3, 1))
            boxes_row.add_widget(b)
            self.load_boxes.append(b)
        root.add_widget(boxes_row)

        from kivy.uix.progressbar import ProgressBar
        self.pbar = ProgressBar(max=100, value=5, size_hint=(0.82, None) if is_mob else (0.5, None), height=dp(14) if is_mob else 16, pos_hint={'center_x': 0.5})
        root.add_widget(self.pbar)

        self.status_lbl = Label(text='Initializing School ERP... 5%', font_size=sp(13.5) if is_mob else 14, bold=True, color=(1, 1, 1, 1), size_hint_y=None, height=dp(28) if is_mob else 30, halign='center')
        root.add_widget(self.status_lbl)
        root.add_widget(BoxLayout(size_hint_y=0.20))

        self.add_widget(root)
        self.pct = 5
        self.box_idx = 0
        Clock.schedule_interval(self._animate_loading, 0.08)

    def _animate_loading(self, dt):
        self.pct = min(100, self.pct + 5)
        self.pbar.value = self.pct
        self.box_idx = (self.box_idx + 1) % len(self.load_boxes)
        for i, box in enumerate(self.load_boxes):
            box.background_color = (1, 0.85, 0, 1) if i == self.box_idx else (0.15, 0.55, 0.3, 1)

        if self.pct < 35:
            self.status_lbl.text = f'Loading School Resources... {self.pct}%'
        elif self.pct < 65:
            self.status_lbl.text = f'Preparing Student & Staff Modules... {self.pct}%'
            if self.pct == 45 and self.manager and not self.manager.has_screen('login'):
                Clock.schedule_once(lambda d: self.manager.add_widget(LoginScreen(name='login')), 0.01)
        elif self.pct < 95:
            self.status_lbl.text = f'Configuring Cloud & Reports... {self.pct}%'
        else:
            self.status_lbl.text = 'Ready! Launching School ERP... 100%'
            Clock.unschedule(self._animate_loading)

            def _launch_next_screen(d):
                rem_file = os.path.join(DATA_DIR, 'Remembered_Login.json')
                if os.path.exists(rem_file):
                    try:
                        import json
                        with open(rem_file, 'r', encoding='utf-8') as fr:
                            saved_u = json.load(fr)
                        if saved_u and isinstance(saved_u, dict) and (saved_u.get('Mobile') or saved_u.get('Name')):
                            App.get_running_app().logged_in_user = saved_u
                            if not self.manager.has_screen('dashboard'):
                                self.manager.add_widget(DashboardScreen(name='dashboard'))
                            self.manager.current = 'dashboard'
                            return
                    except Exception:
                        pass
                if not self.manager.has_screen('login'):
                    self.manager.add_widget(LoginScreen(name='login'))
                self.manager.current = 'login'

            Clock.schedule_once(_launch_next_screen, 0.15)

class SchoolERPApp(App):
    def build(self):
        self.icon = get_exe_safe_path('logo.png')
        Window.bind(on_key_down=self.universal_keyboard_navigation_handler)
        
        sm = ScreenManager()
        sm.add_widget(SplashLoadingScreen(name='splash'))
        return sm

    def universal_keyboard_navigation_handler(self, window, key, scancode, codepoint, modifiers):
        from kivy.uix.textinput import TextInput
        from kivy.uix.spinner import Spinner
        from kivy.uix.button import Button
        from kivy.uix.scrollview import ScrollView
        
        current_focus = window.focus
        if not current_focus or isinstance(current_focus, bool):
            if hasattr(self, 'current_keyboard_active_widget') and self.current_keyboard_active_widget:
                current_focus = self.current_keyboard_active_widget
            else:
                return False
                
        if not hasattr(current_focus, 'parent') or not current_focus.parent:
            return False
            
        parent_layout = current_focus.parent
        if isinstance(parent_layout, ScrollView) and hasattr(parent_layout, 'children'):
            if parent_layout.children:
                parent_layout = parent_layout.children[0]
        elif hasattr(parent_layout, 'parent') and isinstance(parent_layout.parent, ScrollView):
            if parent_layout.parent.children:
                parent_layout = parent_layout.parent.children[0]
                
        if not hasattr(parent_layout, 'children'):
            return False
            
        all_widgets = []
        for w in parent_layout.children:
            if isinstance(w, (TextInput, Spinner, Button)) or 'CustomText' in str(type(w)) or 'CustomSpinner' in str(type(w)) or 'CustomButton' in str(type(w)):
                all_widgets.append(w)
                
        all_widgets.reverse()
        if current_focus not in all_widgets:
            return False
            
        idx = all_widgets.index(current_focus)
        num_widgets = len(all_widgets)
        
        def switch_focus_to_target(target_widget, current_widget):
            if isinstance(current_widget, Button) or 'Button' in str(type(current_widget)):
                current_widget.state = 'normal'
            if hasattr(current_widget, 'is_open') and current_widget.is_open:
                current_widget.is_open = False
                
            self.current_keyboard_active_widget = target_widget
            if isinstance(target_widget, Spinner) or 'Spinner' in str(type(target_widget)) or 'CustomSpinner' in str(type(target_widget)):
                if hasattr(window, 'focus'): window.focus = None
                target_widget.is_open = True
            elif isinstance(target_widget, Button) or 'Button' in str(type(target_widget)) or 'CustomButton' in str(type(target_widget)):
                if hasattr(window, 'focus'): window.focus = None
                target_widget.state = 'down'
            else:
                self.current_keyboard_active_widget = None
                target_widget.focus = True

        if key == 9 and not modifiers:
            next_idx = (idx + 1) % num_widgets
            switch_focus_to_target(all_widgets[next_idx], current_focus)
            return True
        elif key == 9 and 'shift' in modifiers:
            prev_idx = (idx - 1 + num_widgets) % num_widgets
            switch_focus_to_target(all_widgets[prev_idx], current_focus)
            return True
        elif key == 13:
            if isinstance(current_focus, Button) or 'Button' in str(type(current_focus)) or 'CustomButton' in str(type(current_focus)):
                current_focus.state = 'normal'
                current_focus.trigger_action()
                return True
            elif (isinstance(current_focus, Spinner) or 'Spinner' in str(type(current_focus)) or 'CustomSpinner' in str(type(current_focus))) and getattr(current_focus, 'is_open', False):
                current_focus.is_open = False
                return True
            next_idx = (idx + 1) % num_widgets
            switch_focus_to_target(all_widgets[next_idx], current_focus)
            return True
        elif key in (274, 275):
            if (isinstance(current_focus, Spinner) or 'Spinner' in str(type(current_focus)) or 'CustomSpinner' in str(type(current_focus))) and getattr(current_focus, 'is_open', False):
                return False
            if isinstance(current_focus, TextInput) and current_focus.cursor_index() != len(current_focus.text):
                return False 
            next_idx = (idx + 1) % num_widgets
            switch_focus_to_target(all_widgets[next_idx], current_focus)
            return True
        elif key in (273, 276):
            if (isinstance(current_focus, Spinner) or 'Spinner' in str(type(current_focus)) or 'CustomSpinner' in str(type(current_focus))) and getattr(current_focus, 'is_open', False):
                return False 
            if isinstance(current_focus, TextInput) and current_focus.cursor_index() != 0:
                return False 
            prev_idx = (idx - 1 + num_widgets) % num_widgets
            switch_focus_to_target(all_widgets[prev_idx], current_focus)
            return True
            
        return False

if __name__ == '__main__':
    try:
        SchoolERPApp().run()
    except Exception as master_err:
        import traceback
        err_msg = traceback.format_exc()
        from kivy.app import App
        from kivy.core.window import Window
        from kivy.metrics import sp, dp
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.label import Label

        class CrashLogApp(App):
            def build(self):
                sv = ScrollView(do_scroll_x=False, do_scroll_y=True)
                lbl = Label(
                    text=f"APP CRASH LOG:\n\n{err_msg}",
                    size_hint_y=None,
                    font_size=sp(13),
                    text_size=(Window.width - dp(24), None),
                    color=(1, 0.3, 0.3, 1),
                    halign='left',
                    valign='top'
                )
                lbl.bind(texture_size=lbl.setter('size'))
                sv.add_widget(lbl)
                return sv

        CrashLogApp().run()





