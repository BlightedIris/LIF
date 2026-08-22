verilator --cc -Wall -Wno-fatal -GDEPTH=4 --Mdir "test/fifo_ptr/cpp" "designs/neurons/neuron/fifo_ptr"
verilator --cc --exe --build -Wall -Wno-fatal -GDEPTH=4 --Mdir "test/fifo_ptr/cpp" "designs/neurons/neuron/fifo_ptr" "test/fifo_ptr/tb.cpp"
