# use USB to send pictures for the network to analyse them
# sort the pixel data based on the following:
# depending on how many processing cores there are in the input layer
# we want to do
# pixel1 => core 1
# pixel2 => core 2
# ... etc.

# The pixel data is obviously not arranged in this manner as it is sequential

# we need to sort it based on the offsets of the neurons in each core
# Assuming:
# core 1: neurons 0 to 99
# core 2: neurons 100 to 199
# ... etc.

# we want our data to be laid out as:
# pixel0 => core0 => neuron 0
# pixel100 => core1 => neuron 100
# ... etc.

# the number of cores/neurons per core should be passed into the sorter so it can do it automatically

# the interface should be something like:

# def sort_pixels(data, cores, address_width, data_depth):
#    neurons = []
#    if input_neuron_count%len(data):
#        raise BadCoreCount("Number of cores should divide neatly into the number of neurons!")
#    if cores*data_depth > address_width:
#        raise ImpossibleDataPacking(f"The data per address is larger than what the address can take...:\nADDRESS WIDTH: {address_width}\nTOTAL PACKED DATA: {cores*data_depth}")
#    neurons.append(neurons_per_core)
#    pixel_data = []
#    core = 0
#    core_neuron = 0
#    for pixel in data:
#       if core == cores:
#           core = 0
#           core_neuron += 1
#       pixel_data[i] = data[core_neuron+neurons[core]]
#       core += 1
#    return pixel_data


# We also need to send this to the device: Go through corsera module that shows how to do this
# The idea here is that we have a usb device we can send messages to and then on the press of a button on the FPGA/from the python script we can request a new image/override the existing one.

# This means that any address has the n pixel for every core.
# address i --- pixel n --- core 0
#           |-- pixel n --- core 1
#           ...
#           |-- pixel n --- core m
#
# This achieves true parallelisation on the address streaming which (I think) is a good thing?
# I am guessing it also reduces the ammount of processing power it will take to create the cores?

# Finally we need to pack the data so that it fits inside of the addresses based on the width of the bram in the chip. Given the standard is 36b wide we can assume the following:

# def pack_data(pixel_data, core_count, address_width, data_depth):
#    data = 0
#    bit_shift = address_width/core_count - 1
#    packing bits = address_width % core_count
#    for i in range(len(pixel_data)/core_count):
#        address = 0
#        for j in range(core_count,,-1):
#           address = address | pixel_data[i*j+j] << core_count * data_depth + packing_bits
#        data += data << address_width | address

# This should in theory pack the data in the following way:
# | Address | Core | Pixel |
# |---------|------|-------|
# | 0x00000 |  4   |   0   |
# | 0x00000 |  3   |   0   |
# | 0x00000 |  2   |   0   |
# | 0x00000 |  1   |   0   |
# | 0x00000 |  Packing bits   |  -   |

# final look at that address:
# xxxxxxxx xxxxxxxx xxxxxxxx xxxxxxx xxxx
# ^        ^        ^        ^       ^
# |        |        |        |       |
# c4p0     c3p0     c2p0     c1p0    packing bits

# I think this is correct. But I need to test it - Will assume this packing layout when desigining the input neuron.
