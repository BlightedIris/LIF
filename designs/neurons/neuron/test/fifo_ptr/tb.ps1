$MODULE_NAME = "fifo_ptr"
$MODULE_DIR = "designs/neurons/neuron"
$MODULE_FILE = "$MODULE_DIR/$MODULE_NAME.sv"
$TEST_DIR = "$MODULE_DIR/test/$MODULE_NAME"
$CPP_DIR = "$TEST_DIR/cpp"
$TEST_BENCH = "$TEST_DIR/tb.cpp"
$EXE_PATH = "$CPP_DIR/V$MODULE_NAME"
$PARAMS = @(
	"-GDEPTH=4"
)
try {
	rm $EXE_PATH
}catch{
}
verilator --cc -Wall -Wno-fatal @PARAMS $MODULE_FILE
verilator --cc --exe --build -Wall -Wno-fatal @PARAMS -Mdir $CPP_DIR $MODULE_FILE $TEST_BENCH
wsl "$CPP_DIR/V$MODULE_NAME" @PARAMS
