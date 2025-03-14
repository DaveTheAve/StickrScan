import qrcode
import abc
from typing import TYPE_CHECKING, Any, Union
import os
import shutil
import img2pdf
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers import VerticalBarsDrawer, RoundedModuleDrawer
from PIL import Image, ImageDraw, ImageFont
from qrcode.main import QRCode

#----------------------------------#
# ----- START: CONFIGURATION ----- #
#----------------------------------#
test_mode = False    # Set True to fill each printed cell with the first QR code (for alignment testing)
start_position = 1   # 1-indexed starting cell on the print sheet (e.g., set to 13 to start at cell 13)

# Adjust margins and spacing:
# The following values determine the placement of QR codes on the print sheet.
# Adjust these values carefully based on print alignment.
# Each pixel is approximately 0.08467 mm (since the sheet is 300 DPI).
# 10 pixels ≈ 0.85 mm.
# Use this to estimate movement in mm when adjusting values.

target_margin_x = 110  # Left margin in pixels. Increasing this value moves QR codes to the RIGHT.
target_margin_y = 160  # Top margin in pixels. Increasing this value moves QR codes DOWN.

target_spacing_x = 42  # Horizontal spacing (gap) between QR codes. Increasing this value moves columns further apart.
target_spacing_y = 42  # Vertical spacing (gap) between QR codes. Increasing this value moves rows further apart.
#----------------------------------#
# ------ END: CONFIGURATION ------ #
#----------------------------------#



#---------------------------------#
# ------ START: EYE DESIGN ------ #
#---------------------------------#
if TYPE_CHECKING:
    from qrcode.image.base import BaseImage
    from qrcode.main import ActiveWithNeighbors, QRCode

# Courtesy of: https://github.com/lincolnloop/python-qrcode/issues/237#issuecomment-2305426440
class BaseEyeDrawer(abc.ABC):
    needs_processing = True
    needs_neighbors = False
    factory: "StyledPilImage2"

    def initialize(self, img: "BaseImage") -> None:
        self.img = img

    def draw(self):
        (nw_eye_top, _), (_, nw_eye_bottom) = (
            self.factory.pixel_box(0, 0),
            self.factory.pixel_box(6, 6),
        )
        (nw_eyeball_top, _), (_, nw_eyeball_bottom) = (
            self.factory.pixel_box(2, 2),
            self.factory.pixel_box(4, 4),
        )
        self.draw_nw_eye((nw_eye_top, nw_eye_bottom))
        self.draw_nw_eyeball((nw_eyeball_top, nw_eyeball_bottom))

        (ne_eye_top, _), (_, ne_eye_bottom) = (
            self.factory.pixel_box(0, self.factory.width - 7),
            self.factory.pixel_box(6, self.factory.width - 1),
        )
        (ne_eyeball_top, _), (_, ne_eyeball_bottom) = (
            self.factory.pixel_box(2, self.factory.width - 5),
            self.factory.pixel_box(4, self.factory.width - 3),
        )
        self.draw_ne_eye((ne_eye_top, ne_eye_bottom))
        self.draw_ne_eyeball((ne_eyeball_top, ne_eyeball_bottom))

        (sw_eye_top, _), (_, sw_eye_bottom) = (
            self.factory.pixel_box(self.factory.width - 7, 0),
            self.factory.pixel_box(self.factory.width - 1, 6),
        )
        (sw_eyeball_top, _), (_, sw_eyeball_bottom) = (
            self.factory.pixel_box(self.factory.width - 5, 2),
            self.factory.pixel_box(self.factory.width - 3, 4),
        )
        self.draw_sw_eye((sw_eye_top, sw_eye_bottom))
        self.draw_sw_eyeball((sw_eyeball_top, sw_eyeball_bottom))

    @abc.abstractmethod
    def draw_nw_eye(self, position): ...

    @abc.abstractmethod
    def draw_nw_eyeball(self, position): ...

    @abc.abstractmethod
    def draw_ne_eye(self, position): ...

    @abc.abstractmethod
    def draw_ne_eyeball(self, position): ...

    @abc.abstractmethod
    def draw_sw_eye(self, position): ...

    @abc.abstractmethod
    def draw_sw_eyeball(self, position): ...

class CustomEyeDrawer(BaseEyeDrawer):
    def draw_nw_eye(self, position):
        draw = ImageDraw.Draw(self.img)
        draw.rounded_rectangle(
            position,
            fill=None,
            width=self.factory.box_size,
            outline="black",
            radius=self.factory.box_size * 2,
            corners=[True, True, False, True],
        )

    def draw_nw_eyeball(self, position):
        draw = ImageDraw.Draw(self.img)
        draw.rounded_rectangle(
            position,
            fill=True,
            outline="black",
            radius=self.factory.box_size,
            corners=[True, True, False, True],
        )

    def draw_ne_eye(self, position):
        draw = ImageDraw.Draw(self.img)
        draw.rounded_rectangle(
            position,
            fill=None,
            width=self.factory.box_size,
            outline="black",
            radius=self.factory.box_size * 2,
            corners=[True, True, True, False],
        )

    def draw_ne_eyeball(self, position):
        draw = ImageDraw.Draw(self.img)
        draw.rounded_rectangle(
            position,
            fill=True,
            outline="black",
            radius=self.factory.box_size,
            corners=[True, True, True, False],
        )

    def draw_sw_eye(self, position):
        draw = ImageDraw.Draw(self.img)
        draw.rounded_rectangle(
            position,
            fill=None,
            width=self.factory.box_size,
            outline="black",
            radius=self.factory.box_size * 2,
            corners=[True, False, True, True],
        )

    def draw_sw_eyeball(self, position):
        draw = ImageDraw.Draw(self.img)
        draw.rounded_rectangle(
            position,
            fill=True,
            outline="black",
            radius=self.factory.box_size,
            corners=[True, False, True, True],
        )

class StyledPilImage2(StyledPilImage):
    def drawrect_context(self, row: int, col: int, qr: QRCode[Any]):
        box = self.pixel_box(row, col)
        if self.is_eye(row, col):
            drawer = self.eye_drawer
            if getattr(self.eye_drawer, "needs_processing", False):
                return
        else:
            drawer = self.module_drawer

        is_active: Union[bool, ActiveWithNeighbors] = (
            qr.active_with_neighbors(row, col)
            if drawer.needs_neighbors
            else bool(qr.modules[row][col])
        )

        drawer.drawrect(box, is_active)

    def process(self) -> None:
        if getattr(self.eye_drawer, "needs_processing", False):
            self.eye_drawer.factory = self
            self.eye_drawer.draw()
        super().process()
#--------------------------------#
# ------- END: EYE DESIGN ------ #
#--------------------------------#


#----------------------------------#
# ----- START: QR GENERATION ----- #
#----------------------------------#
# Create a folder for QR codes
qr_folder = "./qr_codes"
shutil.rmtree(qr_folder, ignore_errors=True)
os.makedirs(qr_folder, exist_ok=True)

# Read URLs from text file
with open("links.txt", "r") as file:
    urls = [line.strip() for line in file.readlines() if line.strip()]

# Generate QR codes from URLs
qr_images = []
for i, url in enumerate(urls):
    # Generate QR Code with VerticalBarsDrawer and highest error correction
    qr = qrcode.QRCode(
        version=10,  # Adjust size (1-40)
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=3,  # Extra white border helps ease printer alignment.
    )
    qr.add_data(url)
    qr.make(fit=True)

    qr_img = qr.make_image(image_factory=StyledPilImage2,
                           module_drawer=VerticalBarsDrawer(),
                           eye_drawer=CustomEyeDrawer())

    # Add "Scan Me!" text inside a white box with a black border in the center
    draw = ImageDraw.Draw(qr_img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/malayalam/Dyuthi-Regular.ttf", 60)
    except:
        font = ImageFont.load_default()
    text = "Scan\nMe!"

    # Get text size
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    # Calculate center position
    img_width, img_height = qr_img.size
    text_x = (img_width - text_width) // 2
    text_y = (img_height - text_height) // 2

    # Define the white box size with extra padding
    padding = 25  # Space around the text
    box_x1 = text_x - padding
    box_y1 = text_y - padding
    box_x2 = text_x + text_width + padding
    box_y2 = text_y + text_height + padding

    # Draw the white box with rounded corners
    draw.rounded_rectangle([box_x1, box_y1, box_x2, box_y2], fill="white", radius=20)

    # Adjust box to shrink black border inward by 1px for a white outline effect
    border_x1 = box_x1 + 3
    border_y1 = box_y1 + 3
    border_x2 = box_x2 - 3
    border_y2 = box_y2 - 3

    # Define border settings
    border_width = 12
    corner_radius = 15  # Slightly larger for smoother curves
    white_padding = 6  # More white space to separate from the QR code
    border_outer_width = border_width - 4  # Adjusted to balance thickness

    # Draw a solid white background to fully separate from the QR code
    draw.rounded_rectangle([border_x1 - white_padding, border_y1 - white_padding,
                    border_x2 + white_padding, border_y2 + white_padding], fill="white", radius=corner_radius)

    # Draw the black rounded rectangle border
    draw.rounded_rectangle([border_x1, border_y1, border_x2, border_y2],
                           fill="black", radius=corner_radius)

    # Draw the black rounded rectangle border
    draw.rounded_rectangle([border_x1 + border_outer_width, border_y1 + border_outer_width,
                            border_x2 - border_outer_width, border_y2 - border_outer_width],
                           fill="white", radius=corner_radius)

    # Adjusting the cutouts to be thinner and more proportionate
    cutout_width = border_width - 4  # Reducing the cutout width for a more balanced look
    cutout_length = 20  # Length of the cutout along each side

    # Left and Right cutouts
    draw.rectangle([border_x1, (border_y1 + border_y2) // 2 - cutout_length // 2,
                    border_x1 + cutout_width, (border_y1 + border_y2) // 2 + cutout_length // 2], fill="white")
    draw.rectangle([border_x2 - cutout_width, (border_y1 + border_y2) // 2 - cutout_length // 2,
                    border_x2, (border_y1 + border_y2) // 2 + cutout_length // 2], fill="white")

    # Top and Bottom cutouts
    draw.rectangle([(border_x1 + border_x2) // 2 - cutout_length // 2, border_y1,
                    (border_x1 + border_x2) // 2 + cutout_length // 2, border_y1 + cutout_width], fill="white")
    draw.rectangle([(border_x1 + border_x2) // 2 - cutout_length // 2, border_y2 - cutout_width,
                    (border_x1 + border_x2) // 2 + cutout_length // 2, border_y2], fill="white")

    # Centered "Scan Me" text in black
    text_offset = text_height * 0.05  # Move text up by ~15% of its height
    draw.text((text_x, text_y - text_offset), text, font=font, fill="black", align="center")

    # Save QR Code
    qr_filename = f"{qr_folder}/qr_{i+1}.png"
    qr_img.save(qr_filename)
    qr_images.append(qr_img)

print(f"Generated {len(qr_images)} QR codes in '{qr_folder}'.")
#----------------------------------#
# ------ END: QR GENERATION ------ #
#----------------------------------#



#---------------------------------------------#
# ----- START: PRINTER SHEET GENERATION ----- #
#---------------------------------------------#
# Print sheet parameters (8.5" x 11" at 300 DPI)
sheet_width = 2550   # 8.5 inches
sheet_height = 3300  # 11 inches
qr_size = 295        # QR code size in pixels (can be adjusted for alignment)
cols = 7
rows = 9
total_cells = cols * rows

# Create a blank sheet
sheet = Image.new("RGB", (sheet_width, sheet_height), "white")

if test_mode:
    # Use the first QR code for every filled square for alignment testing.
    base_qr = qr_images[0]
    for cell_index in range(total_cells):
        # Skip cells before the start position.
        if cell_index < start_position - 1:
            continue
        x = target_margin_x + (cell_index % cols) * (qr_size + target_spacing_x)
        y = target_margin_y + (cell_index // cols) * (qr_size + target_spacing_y)
        qr_resized = base_qr.resize((qr_size, qr_size))
        sheet.paste(qr_resized, (x, y))
        # Label each square with its grid number for visual reference.
        draw = ImageDraw.Draw(sheet)
        label = f"{cell_index + 1}"
        try:
            label_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
        except:
            label_font = ImageFont.load_default()
        draw.text((x + 5, y + 5), label, fill="red", font=label_font)
else:
    current_qr_index = 0
    for cell_index in range(total_cells):
        # Skip cells before the start position.
        if cell_index < start_position - 1:
            continue
        if current_qr_index >= len(qr_images):
            break
        x = target_margin_x + (cell_index % cols) * (qr_size + target_spacing_x)
        y = target_margin_y + (cell_index // cols) * (qr_size + target_spacing_y)
        qr_resized = qr_images[current_qr_index].resize((qr_size, qr_size))
        sheet.paste(qr_resized, (x, y))
        current_qr_index += 1

# Save the final print sheet
output_filename = 'qr_print_sheet'
sheet.save(f"{output_filename}.png")

with open(f"{output_filename}.pdf", "wb") as f:
    f.write(img2pdf.convert(f"{output_filename}.png", layout_fun=img2pdf.get_layout_fun((2550, 3300))))
os.remove(f"{output_filename}.png")
print(f"Saved print-ready QR code sheet as '{output_filename}.pdf'.")
#-------------------------------------------#
# ----- END: PRINTER SHEET GENERATION ----- #
#-------------------------------------------#



#---------------------------------#
# ----- START: DO SOMETHING ----- #
#---------------------------------#
import subprocess
# subprocess.run(["okular", f'{output_filename}.pdf'])
subprocess.run(["lp", "-o", "media=Letter", "-o", "media-type=Com.hp.specialtyMatte", "-o", "resolution=300dpi", "-o", "page-left=0", "-o", "page-right=0", "-o", "page-top=0", "-o", "page-bottom=0", "-o", "fit-to-page=no", "-o", "position=top-left", "-o", "print-quality=5", f"{output_filename}.pdf"])

# lp -o media=Letter -o media-type=Com.hp.specialtyMatte -o resolution=300dpi -o page-left=0 -o page-right=0 -o page-top=0 -o page-bottom=0 -o fit-to-page=no -o position=top-left -o print-quality=1 qr_print_sheet.pdf
#---------------------------------#
# ------ END: DO SOMETHING ------ #
#---------------------------------#