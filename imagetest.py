import sys
from PIL import Image
import math



# https://download4.epson.biz/sec_pubs/pos/reference_en/escpos/esc_asterisk.html
# CMD_STR = b"\x1b*" #ESC *
# CMD_STR += b"\x00" # m = 0 -> 8-dot single density
#
# H_pixels=9999# how many horizontal pixels there are
#
# CMD_STR += bytes([H_pixels & 0xff, (H_pixels & 0xff00) >> 8 ])
# # CMD_STR += b"\x08\x00" # little endian number of dots horizontally (32 = 8 * 4)
#
# for i in range(H_pixels):
#     if i < (256 + 32):
#         my_byte = b"\xff"
#     else:
#         my_byte = b"\xaa"
#     CMD_STR += my_byte
# # CMD_STR += b"\xff\xff\xff\xff" # image data
# # CMD_STR += b"\x0f\x0f\x0f\x0f" # image data
# sys.stdout.buffer.write(b"{{{BEGIN -> \n")
# sys.stdout.buffer.write(CMD_STR)
# sys.stdout.buffer.write(b"\n <- END}}}")
# sys.stdout.buffer.write(b"\n"*4)
# sys.stdout.buffer.write(b"\x1b\x69\n\n")


double_density_receipt_width = 512+64 # double density
single_density_receipt_width = 256+32 # single density
receipt_width = double_density_receipt_width

vertical_bits_in_stripe = [8,24][0] # must be 8 or 24


def resize_image(img, receipt_width):
    # Transform input image into size we need
    og_width, og_height = img.size

    size_down_ratio = receipt_width / og_width
    new_width, new_height = int(size_down_ratio * og_width), int(size_down_ratio * og_height)

    # TODO: figure out why I gotta do this (is it bc I'm doign single density byte whatever? do I need the 24bits thing?)
    new_height = new_height // 3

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

    CMD_STR = b"\x1b\x33\x00" # set line spacing to minimum

    # Actual Image Data
    if vertical_bits_in_stripe == 8:
        CMD_STR += get_img_data_8bits(BASE_CMD_STR, img)
    elif vertical_bits_in_stripe == 24:
        pass
        # CMD_STR += get_img_data_24bits(BASE_CMD_STR, img)
    else:
        print("ERROR! Got vertical_bits_in_stripe =", vertical_bits_in_stripe, "should be 8 or 24")
    return CMD_STR

def get_pixel_default_0(pixels, coords):
    try:
        return int(pixels[coords[0], coords[1]])
    except IndexError:
        return 0

def get_img_data_8bits(base_cmd_str, img):
    CMD_STR = b""
    pixels = img.load()
    width, height = img.size
    for byte_row in range(math.ceil(height / 8)):
        CMD_STR += b"\n" + base_cmd_str
        byte_row = byte_row * 8
        for pixel_column in range(width):
            bits = [get_pixel_default_0(pixels, [pixel_column, byte_row + 0]) == 0,
                    get_pixel_default_0(pixels, [pixel_column, byte_row + 1]) == 0,
                    get_pixel_default_0(pixels, [pixel_column, byte_row + 2]) == 0,
                    get_pixel_default_0(pixels, [pixel_column, byte_row + 3]) == 0,
                    get_pixel_default_0(pixels, [pixel_column, byte_row + 4]) == 0,
                    get_pixel_default_0(pixels, [pixel_column, byte_row + 5]) == 0,
                    get_pixel_default_0(pixels, [pixel_column, byte_row + 6]) == 0,
                    get_pixel_default_0(pixels, [pixel_column, byte_row + 7]) == 0]
            # print("bits is", bits)
            my_byte = bits[0] * 0x80 + bits[1] * 0x40 + bits[2] * 0x20 + bits[3] * 0x10 + bits[4] * 0x08 + bits[5] * 0x04 + bits[6] * 0x02 + bits[7] * 0x01
            # print("byte is", my_byte)
            my_byte = bytes([my_byte & 0xff])
            CMD_STR += my_byte

    return CMD_STR

def main():
    img = Image.open("./aidan.jpeg")
    img = Image.open("./onedoesnotsimply.png")
    # img = Image.open("./sponge.png")
    img = Image.open("./lena.png")
    img = resize_image(img, receipt_width)
    img = convert_img_to_pure_BW(img)

    CMD_STR = get_ESC_command_str(img, receipt_width, vertical_bits_in_stripe)

    sys.stdout.buffer.write(CMD_STR)

main()
