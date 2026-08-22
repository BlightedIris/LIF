verilator --cc --exe --build -Wall -Wno-fatal -GDEPTH=4 --Mdir "test/fifo_ptr/bin" "designs/neurons/neuron/fifo_ptr" "test/fifo_ptr/cpp/tb.cpp"
