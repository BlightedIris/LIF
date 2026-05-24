module weight_manager #(
    parameter int INPUT_C = 10,
    parameter int B_DEPTH = 16,
    parameter logic signed [INPUT_C*B_DEPTH-1:0] WEIGHTS = {INPUT_C{B_DEPTH'(1)}}
) (
    input logic sINs [0:INPUT_C-1],
    output logic signed [B_DEPTH-1:0] W_Status
);
    integer n;
    logic signed [B_DEPTH-1:0] sum_acc;

    always_comb begin
        sum_acc = '0;
        for (n = 0; n < INPUT_C; n++) begin
            if (sINs[n]) begin
                sum_acc = sum_acc + $signed(WEIGHTS[(n+1)*B_DEPTH-1 -: B_DEPTH]);
            end
        end
    end

    assign W_Status = sum_acc;

endmodule
