module weight_manager #(
    parameter int INPUT_C,
    parameter int B_DEPTH
) (
    input logic signed [B_DEPTH-1:0] WEIGHTS [0:INPUT_C-1],
    input logic [INPUT_C-1:0]sINs,
    output logic signed [B_DEPTH-1:0] W_SUM
);
    integer n;
    logic signed [B_DEPTH-1:0] sum_acc;

    always_comb begin
        sum_acc = '0;
        for (n = 0; n < INPUT_C; n++) begin
            if (sINs[n]) begin
                sum_acc = sum_acc + WEIGHTS[n];
            end
        end
    end

    assign W_SUM = sum_acc;

endmodule
