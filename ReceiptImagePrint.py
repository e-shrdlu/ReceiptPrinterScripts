#!/usr/bin/env python3
import sys
from PIL import Image
import math
import argparse



# https://download4.epson.biz/sec_pubs/pos/reference_en/escpos/esc_asterisk.html

double_density_receipt_width = 512+64 # double density
single_density_receipt_width = 256+32 # single density
receipt_width = double_density_receipt_width

vertical_bits_in_stripe = [8,24][0] # must be 8 or 24


def resize_image(img, receipt_width, vertical_bits_in_stripe, custom_scale=1.0):
    # Transform input image into size we need
    og_width, og_height = img.size

    size_down_ratio = receipt_width / og_width * custom_scale
    new_width, new_height = int(size_down_ratio * og_width), int(size_down_ratio * og_height)

    # if single density vs double density, need to make twice as tall
    if receipt_width == single_density_receipt_width:
        new_height = new_height * 2
    # 8 vs 24 bits in each "stripe", if 8 we need 3 times as small
    new_height = new_height // 3 if vertical_bits_in_stripe == 8 else new_height


    # print("new_width, new_height: ", new_width, new_height)

    new_img = img.resize((new_width, new_height))

    return new_img

def convert_img_to_pure_BW(img):
    return img.convert('1') # CONVERT TO B&W

def get_ESC_command_str(img, receipt_width, vertical_bits_in_stripe):
    # https://download4.epson.biz/sec_pubs/pos/reference_en/escpos/esc_asterisk.html

    new_size = img.size
    new_width, new_height = new_size

    image_print_mode_byte = 0x00
    if receipt_width > single_density_receipt_width: # turn on double-density if img would not fit with single density with specified width
        image_print_mode_byte |= 0x01

    if vertical_bits_in_stripe not in [8, 24]:
        print("ERROR! vertical_bits_in_stripe needs to be 8 or 24")
        exit(1)
    if vertical_bits_in_stripe == 24:
        image_print_mode_byte |= 0x20

    BASE_CMD_STR = b"\x1b*" # "ESC *" command
    BASE_CMD_STR += bytes([image_print_mode_byte & 0xff]) # param to "ESC *" command -- "m" in docs -- defines vertical & horizontal pixel density
    BASE_CMD_STR += bytes([new_width & 0xff, (new_width & 0xff00) >> 8 ]) # little endian width

    # CMD_STR = b"\x1b\x33\x00" # set line spacing to minimum
    CMD_STR = b"\x1b\x33\x00" # set line spacing to minimum

    # Actual Image Data
    if vertical_bits_in_stripe in [8, 24]:
        CMD_STR += get_img_data_8bits(BASE_CMD_STR, img, vertical_bits_in_stripe)
    else:
        print("ERROR! Got vertical_bits_in_stripe =", vertical_bits_in_stripe, "should be 8 or 24")
    return CMD_STR

def get_pixel_default_0(pixels, coords):
    try:
        return int(pixels[coords[0], coords[1]])
    except IndexError:
        return 0

def get_img_data_8bits(base_cmd_str, img, vertical_bits):
    CMD_STR = b""
    pixels = img.load()
    width, height = img.size
    for byte_row in range(math.ceil(height / vertical_bits)):
        CMD_STR += b"\n" + base_cmd_str
        byte_row = byte_row * vertical_bits
        for pixel_column in range(width):
            bits = [get_pixel_default_0(pixels, [pixel_column, byte_row + i]) == 0 for i in range(vertical_bits)]

            # convert bits to bytes
            my_bytes = int(''.join([str(int(x)) for x in bits]),2).to_bytes(vertical_bits//8, "big")
            CMD_STR += my_bytes

    return CMD_STR + b"\x1b@\n"

def parse_args():
    parser = argparse.ArgumentParser(
            prog='ReceiptImagePrint',
            description='writes the ESC/POS bytestream to stdout which would print out a given image on a receipt printer',
            epilog='enjoy bud. see here for more about the ESC/POS image stuff: https://download4.epson.biz/sec_pubs/pos/reference_en/escpos/esc_asterisk.html')
    parser.add_argument("infile", nargs="?", type=argparse.FileType('rb'), default=sys.stdin.buffer, help="filename for image. if no filename default to stdin")
    parser.add_argument("-v24", action="store_true", help="use vertical bit height of 24-bits per line, rather than 8 (default)")
    parser.add_argument("-s", "--single-density", action="store_true", help="use single-density rather than double-density horizontally (pixels are twice as wide")
    parser.add_argument("-c", "--cut-paper", action="store_true", help="when finished, cut paper")
    parser.add_argument("--scale", help="decimal 0-1, will scale image by this number", default=1.0)
    args = parser.parse_args()
    return args

def main():
    args = parse_args()
    vertical_bits_in_stripe = [8,24][args.v24] # 24 if user passed -v24 flag
    receipt_width = [double_density_receipt_width, single_density_receipt_width][args.single_density] # single if user passed --single-density flag
    img = Image.open(args.infile)
    img = resize_image(img, receipt_width, vertical_bits_in_stripe, custom_scale=float(args.scale))
    img = convert_img_to_pure_BW(img)
    CMD_STR = get_ESC_command_str(img, receipt_width, vertical_bits_in_stripe)
    if args.cut_paper:
        CMD_STR += b"\n\n\n\n\x1b\x69\n"
    # CMD_STR += b"\n\xb1\x40\n" # reset formatting changes we've made
    sys.stdout.buffer.write(CMD_STR)

if __name__ == "__main__":
    main()
