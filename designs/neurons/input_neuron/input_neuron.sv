module input_neuron #(
    parameter int INPUT_VALUE_RANGE,
    parameter int B_DEPTH
) (
    input logic CLK, RST,
    input logic [B_DEPTH-1:0] STIMULUS,
    output logic sOUT 
);
    logic [B_DEPTH:0] MEMBRANE_V = '0;
    
    assign sOUT = MEMBRANE_V >= INPUT_VALUE_RANGE;

    always_ff @(posedge CLK) begin
        if (RST) begin
            MEMBRANE_V <= 0;
        end
        else begin
            if (sOUT)
                MEMBRANE_V <= 0;
            else
                MEMBRANE_V <= MEMBRANE_V + STIMULUS;
        end
    end

endmodule