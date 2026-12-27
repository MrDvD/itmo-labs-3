`timescale 1ns / 1ps

module main
(
	input wire clk,
	input wire start, reset,
	input reg[15:0] a, b,
	output reg[16:0] c,
	output reg[16:0] fictious_c,
	output wire done,
	output wire start_status,
	output reg [7:0] seg_sel,
	output reg [7:0] seg_data
);
	wire sum_start, sum_done;
	reg[15:0] sum_a, sum_b, sum_c;
	wire sum_done1, sum_done2, sum_done3;
	wire sum_start1, sum_start2, sum_start3;
	reg[15:0] sum_a1, sum_a2, sum_a3;
	reg[15:0] sum_b1, sum_b2, sum_b3;
	reg start_buf, start_buf_next;
	reg done_buf, done_buf_next;
	
	reg[31:0] mul_c;
	reg[15:0] mul_a, mul_b;
	wire mul_start, mul_done;
	
	wire sqrt_start, sqrt_done;
	wire cbrt_start, cbrt_done;
	
	reg[15:0] sqrt_x, sqrt_y;
	reg[15:0] cbrt_x, cbrt_y;
	
	reg[16:0] result_buf, result_buf_next;
	
	always @(posedge clk) begin
		result_buf <= result_buf_next;
		start_buf <= start_buf_next;
		done_buf <= done_buf_next;
	end
	
	assign done = done_buf;
	assign start_status = start_buf;
	
	always @* begin
		result_buf_next = result_buf;
		start_buf_next = start_buf;
		fictious_c = c;
		if (done) begin
			result_buf_next = c;
		end
		if (~start) begin
			start_buf_next = 1;
		end
		if (~reset) begin
			start_buf_next = 0;
		end
	end
	
	// summator_pipelined sum_instance(
	// 	.clk(clk),
	// 	.start(sum_start),
	// 	.done(sum_done),
	// 	.a(sum_a), .b(sum_b),
	// 	.c(sum_c)
	// );
	// multiplier_pipelined mul_instance(
	// 	.clk(clk),
	// 	.start(mul_start),
	// 	.done(mul_done),
	// 	.a(mul_a), .b(mul_b),
	// 	.c(mul_c)
	// );
	
	// square_root_pipelined sqrt_instance(
	// 	.clk(clk),
	// 	.start(sqrt_start),
	// 	.done(sqrt_done),
	// 	.x(sqrt_x), .y(sqrt_y),
		
	// 	.start_sub(sum_start1),
	// 	.done_sub(sum_done),
	// 	.x_sub_arg(sum_a1), .b_sub_arg(sum_b1),
	// 	.x_sub_res(sum_c)
	// );
	// cubic_root_pipelined cbrt_instance(
	// 	.clk(clk),
	// 	.start(cbrt_start),
	// 	.done(cbrt_done),
	// 	.x(cbrt_x), .y(cbrt_y),
		
	// 	.start_sub(sum_start2),
	// 	.done_sub(sum_done),
	// 	.x_sub_arg(sum_a2), .b_sub_arg(sum_b2),
	// 	.x_sub_res(sum_c),
		
	// 	.start_mul(mul_start),
	// 	.done_mul(mul_done),
	// 	.a_mul_arg(mul_a), .b_mul_arg(mul_b),
	// 	.c_mul_res(mul_c)
	// );
	// function_result_pipelined fn_instance(
	// 	.clk(clk),
	// 	.start(start_buf),
	// 	.done(done_buf_next),
	// 	.a(~a), .b(~b),
	// 	.c(c),
		
	// 	.start_add(sum_start3),
	// 	.done_add(sum_done),
	// 	.a_add_arg(sum_a3), .b_add_arg(sum_b3),
	// 	.c_add_res(sum_c),
		
	// 	.start_sqrt(sqrt_start),
	// 	.done_sqrt(sqrt_done),
	// 	.x_sqrt_arg(sqrt_x),
	// 	.y_sqrt_res(sqrt_y),
		
	// 	.start_cbrt(cbrt_start),
	// 	.done_cbrt(cbrt_done),
	// 	.x_cbrt_arg(cbrt_x),
	// 	.y_cbrt_res(cbrt_y)
	// );
	
	// multiplexer sum_ctrl(
	// 	.a1(sum_a1), .b1(sum_b1), .a2(sum_a2), .b2(sum_b2), .a3(sum_a3), .b3(sum_b3),
	// 	.start1(sum_start1), .start2(sum_start2), .start3(sum_start3),
	// 	.a(sum_a), .b(sum_b),
	// 	.start(sum_start)
	// );
	
	seg_indicator inds(
		.clk(clk),
		.result(result_buf),
		.seg_sel(seg_sel),
		.seg_data(seg_data)
	);
endmodule

module sum_module_testbench;
	bit clk, start, done;
	reg [15:0] a, b, c;
	reg [15:0] idx, idx_done;
	
	reg [15:0] test_data [3][10] = '{
		'{16'd2, 16'd0, 16'd8, 16'd0, 16'd65534, 16'd0, 16'd1, 16'd2346, 16'd32767, 16'd32768},
		'{16'd2, 16'd6, 16'd9, 16'd0, 16'd1, 16'd65535, 16'd0, 16'd8793, 16'd100, 16'd65436},
		'{16'd4, 16'd6, 16'd17, 16'd0, 16'd65535, 16'd65535, 16'd1, 16'd11139, 16'd32867, 16'd32668}
	};
	
	initial begin
		idx = 0;
		start = 0;
		idx_done = 0;
	end
	
	always #10 clk = ~clk;

	always @(posedge clk) begin
		if (idx < 10) begin
			idx += 1;
		end
		if (done) begin
			$display("[sum_module_testbench] sum of %0d and %0d is %0d, actual %0d", test_data[0][idx_done], test_data[1][idx_done], c, test_data[2][idx_done]);
			idx_done += 1;
		end
	end

	always @(idx) begin
		if (idx < 10) begin
			start = 1;
			a = test_data[0][idx];
			b = test_data[1][idx];
		end else begin
			start = 0;
		end
	end

	summator_pipelined sum_instance(
		.clk(clk),
		.start(start),
		.done(done),
		.a(a), .b(b),
		.c(c)
	);
endmodule

module multiply_module_testbench;
	bit clk, start, done;
	reg [15:0] a, b;
	reg [15:0] idx, idx_done;
	reg [31:0] c;
	
	reg [15:0] test_args [2][10] = '{
		'{16'd2, 16'd0, 16'd8, 16'd65535, 16'd1, 16'd10, 16'd255, 16'd32768, 16'd1234, 16'd65535},
		'{16'd2, 16'd6, 16'd9, 16'd65535, 16'd1, 16'd100, 16'd256, 16'd2, 16'd5678, 16'd1}
	};
	
	reg [31:0] test_outs [10] = '{32'd4, 32'd0, 32'd72, 32'd4294836225, 32'd1, 32'd1000, 32'd65280, 32'd65536, 32'd7006652, 32'd65535};
	
	initial begin
		idx = 0;
		start = 0;
		idx_done = 0;
	end
	
	always #10 clk = ~clk;

	always @(posedge clk) begin
		if (idx < 10) begin
			idx += 1;
		end
		if (done) begin
			$display("[multiply_module_testbench] multiply of %0d and %0d is %0d, actual %0d", test_args[0][idx_done], test_args[1][idx_done], c, test_outs[idx_done]);
			idx_done += 1;
		end
	end

	always @(idx) begin
		if (idx < 10) begin
			start = 1;
			a = test_args[0][idx];
			b = test_args[1][idx];
		end else begin
			start = 0;
		end
	end
	
	multiplier_pipelined mul_instance(
		.clk(clk),
		.start(start),
		.done(done),
		.stall_in(0),
		.a(a), .b(b),
		.c(c)
	);
endmodule

module sqrt_module_testbench;
	bit clk, start, done, reset, stall_out;
	reg [15:0] x, y;
	
	bit start_sub, done_sub, enqueue_sub;
	reg [15:0] a_sub_sqrt, b_sub_sqrt, c_sub_sqrt;
	reg [15:0] a_sub_queue, b_sub_queue;
	reg [2:0] stage_idx_in, stage_idx_out;

	reg [15:0] idx, idx_done;
	
	reg [15:0] test_data [2][10] = '{
		'{16'd0, 16'd1, 16'd2, 16'd3, 16'd4, 16'd9, 16'd15, 16'd16, 16'd25, 16'd65535},
		'{16'd0, 16'd1, 16'd1, 16'd1, 16'd2, 16'd3, 16'd3, 16'd4, 16'd5, 16'd255}
	};
	
	initial begin
		reset = 1;
		#3
		reset = 0;
		idx = 0;
		start = 0;
		idx_done = 0;
	end
	
	always #10 clk = ~clk;
	
	always @(posedge clk) begin
		if (!stall_out && idx < 10) begin
			idx += 1;
		end
	end

	always @(idx) begin
		start = 0;
		x = 16'd0;
		if (!stall_out && idx < 10) begin
			start = 1;
			x = test_data[0][idx];
		end
	end
	
	always @(posedge done) begin
		$display("[sqrt_module_testbench] sqrt of %0d is %0d, actual %0d", test_data[0][idx_done], y, test_data[1][idx_done]);
		idx_done += 1;
	end

	square_root_pipelined sqrt_instance(
		.clk(clk),
		.start(start),
		.done(done),
		.x(x), .y(y),
		
		.start_sub(enqueue_sub), .done_sub(done_sub),
		.x_sub_arg(a_sub_sqrt), .b_sub_arg(b_sub_sqrt),
		.x_sub_res(c_sub_sqrt),
		
		.stage_idx_in(stage_idx_out),
		.stage_idx_out(stage_idx_in),

		.stall_in(1'b0),
		.stall_out(stall_out)
	);

	shift_registers_queue #(
		.REG_WIDTH(16),
		.Q_LENGTH(8)
	) a_queue (
		.clk(clk),
		.reset(reset),
		.insert(enqueue_sub),
		.request(enqueue_sub),
		.data_in(a_sub_sqrt),
		.data_out(a_sub_queue)
	);

	shift_registers_queue #(
		.REG_WIDTH(16),
		.Q_LENGTH(8)
	) b_queue (
		.clk(clk),
		.reset(reset),
		.insert(enqueue_sub),
		.request(enqueue_sub),
		.data_in(b_sub_sqrt),
		.data_out(b_sub_queue)
	);

	shift_registers_queue #(
		.REG_WIDTH(3),
		.Q_LENGTH(8)
	) num_queue (
		.clk(clk),
		.reset(reset),
		.insert(enqueue_sub),
		.request(done_sub),
		.data_in(stage_idx_in),
		.data_out(stage_idx_out)
	);
	
	summator_pipelined sum_instance(
		.clk(clk),
		.start(enqueue_sub),
		.done(done_sub),
		.a(a_sub_queue), .b(b_sub_queue),
		.c(c_sub_sqrt)
	);
endmodule

module cbrt_module_testbench;
	bit clk, start, done, reset, stall_out;
	reg [15:0] x, y;

	reg [15:0] idx, idx_done;
	
	reg [15:0] test_data [2][10] = '{
		'{16'd8, 16'd343, 16'd125, 16'd27, 16'd68, 16'd1, 16'd65535, 16'd512, 16'd1000, 16'd1728},
		'{16'd2, 16'd7, 16'd5, 16'd3, 16'd4, 16'd1, 16'd40, 16'd8, 16'd10, 16'd12}
	};
	
	initial begin
		reset = 1;
		#3
		reset = 0;
		idx = 0;
		start = 0;
		idx_done = 0;
	end
	
	always #10 clk = ~clk;

	always @(posedge clk) begin
		if (!stall_out && idx < 10) begin
			idx += 1;
		end
	end

	always @(idx) begin
		start = 0;
		x = 16'd0;
		if (!stall_out && idx < 10) begin
			start = 1;
			x = test_data[0][idx];
		end
	end
	
	always @(posedge done) begin
		$display("[cbrt_module_testbench] cbrt of %0d is %0d, actual %0d", test_data[0][idx_done], y, test_data[1][idx_done]);
		idx_done += 1;
	end

	cubic_root_pipelined cbrt_instance (
		.clk(clk),
		.start(start),
		.reset(reset),
		.done(done),
		.x(x),
		.y(y),
		.stall_out(stall_out)
	);
endmodule

module function_result_testbench;
	bit clk, start, done, reset, stall_out;
	reg [15:0] a, b, c;
	reg [15:0] idx, idx_done;
	
	reg [15:0] test_data [3][10] = '{
		'{16'd8, 16'd512, 16'd0, 16'd65535, 16'd65535, 16'd27, 16'd1, 16'd1000, 16'd2, 16'd65535},
		'{16'd4, 16'd49, 16'd1, 16'd65535, 16'd0, 16'd16, 16'd0, 16'd10000, 16'd2, 16'd1},
		'{16'd4, 16'd15, 16'd1, 16'd295, 16'd40, 16'd7, 16'd1, 16'd110, 16'd2, 16'd41}
	};
	
	initial begin
		reset = 1;
		#3
		reset = 0;
		idx = 0;
		start = 0;
		idx_done = 0;
	end
	
	always #10 clk = ~clk;

	always @(posedge clk) begin
		if (!stall_out && idx < 10) begin
			idx += 1;
		end
	end
	
	always @(idx) begin		
		start = 0;
		a = 16'd0;
		b = 16'd0;
		if (!stall_out && idx < 10) begin
			start = 1;
			a = test_data[0][idx];
			b = test_data[1][idx];
		end
	end
	
	always @(posedge done) begin
		$display("[function_module_testbench] #%0d: expected %0d, actual %0d", idx, test_data[2][idx], c);
		idx_done += 1;
	end
	
	function_result_pipelined test_function (
		.clk(clk),
		.start(start),
		.done(done),
		.a(a), .b(b), .c(c),
		.stall_out(stall_out)
	);
endmodule

module summator_pipelined
(
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] a, b,
	output reg [15:0] c
);
	reg [15:0] c_buf, c_buf_next, c_res;
	bit done_q, done_next;
	
	assign c_res = a + b;
	assign c = c_buf;
	assign done = done_q;
	
	always @(posedge clk) begin
		c_buf <= c_buf_next;
		done_q <= done_next;
	end
	
	always @* begin
		c_buf_next = c_buf;
		done_next = 1'b0;
		if (start) begin
			c_buf_next = c_res;
			done_next = 1'b1;
		end
	end
endmodule

module mult_stage
#(
	parameter int STAGE_IDX = 0
) (
	input wire clk,
	input wire valid_in,
	input reg [15:0] a_in,
	input reg [15:0] b_in,
	input reg [31:0] part_res_in,
	output bit valid_out,
	output reg [15:0] a_out,
	output reg [15:0] b_out,
	output reg [31:0] part_res_out
);
	reg [31:0] part_res_out_next;
	
	always @* begin
		if (b_in[STAGE_IDX]) begin
			part_res_out_next = part_res_in + ({16'b0, a_in} << STAGE_IDX);
		end else begin
			part_res_out_next = part_res_in;
		end
	end

	always @(posedge clk) begin
		valid_out <= valid_in;
		a_out <= a_in;
		b_out <= b_in;
		part_res_out <= part_res_out_next;
	end
endmodule

module multiplier_pipelined (
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] a,
	input reg [15:0] b,
	output reg [31:0] c
);
	reg valid_bus [0:16];
	reg [15:0] a_bus [0:16];
	reg [15:0] b_bus [0:16];
	reg [31:0] part_res_bus [0:16];

	assign valid_bus[0] = start;
	assign a_bus[0] = a;
	assign b_bus[0] = b;
	assign part_res_bus[0] = 32'b0;
	assign done = valid_bus[16];
	assign c = part_res_bus[16];

	genvar i;
	generate
		for (i = 0; i < 16; i++) begin : mul_stage_loop
			mult_stage #(
				.STAGE_IDX(i)
			) u_stage (
				.clk(clk),
				.valid_in(valid_bus[i]),
				.a_in(a_bus[i]),
				.b_in(b_bus[i]),
				.part_res_in(part_res_bus[i]),
				.valid_out(valid_bus[i+1]),
				.a_out(a_bus[i+1]),
				.b_out(b_bus[i+1]),
				.part_res_out(part_res_bus[i+1])
			);
		end
	endgenerate
endmodule

module sqrt_minor_stage0 (
	input  logic        clk,
	input  logic        stall_in,
	output logic        stall_out,
	input  logic        valid_in,
	input  logic [15:0] x_in,
	input  logic [15:0] y_in,
	output logic        valid_out,
	output logic [15:0] x_out,
	output logic [15:0] y_out
);
	bit valid_out_next;
	bit [15:0] x_out_next, y_out_next;

	always @* begin
		stall_out = 0;
		valid_out_next = 0;
		x_out_next = 0;
		y_out_next = 0;

		if (valid_in) begin
			valid_out_next = valid_in;
			x_out_next = x_in;
			y_out_next = (y_in >> 1);
		end
	end

	always @(posedge clk) begin
		if (!stall_in) begin
			valid_out <= valid_out_next;
			x_out <= x_out_next;
			y_out <= y_out_next;
		end
	end
endmodule

module sqrt_minor_stage1
#(
	parameter logic [15:0] M_MASK
) (
	input wire clk,
	input wire stall_in,
	output bit stall_out,
	input wire valid_in,
	input wire [15:0] x_in,
	input wire [15:0] y_in,
	output bit valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output bit start_sub,
	input wire done_sub,
	output reg [15:0] x_sub_arg,
	output reg [15:0] b_sub_arg,
	input wire [15:0] x_sub_res
);
	typedef enum bit {
		IDLE,
		WAIT
	} state_t;

	state_t state, state_next;

	bit [15:0] b, next_x_out, next_y_out;
	bit need_sub, next_valid_out;

	assign b = (y_in << 1) | M_MASK;
	assign need_sub = x_in >= b;
	assign x_sub_arg = x_in;
	assign b_sub_arg = -b;

	always @* begin
		state_next = state;
		next_x_out = 16'b0;
		next_y_out = 16'b0;
		next_valid_out = 1'b0;
		start_sub = 1'b0;
		stall_out = 1'b0;

		case (state)
			IDLE: begin
				if (!stall_in & valid_in) begin
					if (need_sub) begin
						stall_out = 1'b1;
						start_sub = 1'b1;
						state_next = WAIT;
					end else begin
						next_x_out = x_in;
						next_y_out = y_in;
						next_valid_out = valid_in;
					end
				end
			end

			WAIT: begin
				stall_out = 1'b1;
				if (done_sub) begin
					stall_out = 1'b0;
					next_x_out = x_sub_res;
					next_y_out = y_in | M_MASK;
					next_valid_out = valid_in;
					state_next = IDLE;
				end
			end

			default: state_next = IDLE;
		endcase
	end

	always @(posedge clk) begin	
		if (!stall_in) begin
			state <= state_next;
			valid_out <= next_valid_out;
			x_out <= next_x_out;
			y_out <= next_y_out;
		end
	end
endmodule

module sqrt_major_stage #(
	parameter reg [15:0] M_MASK
) (
	input wire clk,
	input wire stall_in,
	output bit stall_out,
	input wire valid_in,
	input wire [15:0] x_in,
	input wire [15:0] y_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output bit start_sub,
	input wire done_sub,
	output reg [15:0] x_sub_arg,
	output reg [15:0] b_sub_arg,
	input wire [15:0] x_sub_res
);
	reg valid_between;
	reg [15:0] x_between;
	reg [15:0] y_between;

	bit stall_out_m1, stall_out_m2;
	assign stall_out = stall_out_m1 | stall_out_m2;

	sqrt_minor_stage0 u_mu0 (
		.clk(clk),
		.stall_in(stall_in | stall_out_m2),
		.stall_out(stall_out_m1),
		.valid_in(valid_in),
		.x_in(x_in),
		.y_in(y_in),
		.valid_out(valid_between),
		.x_out(x_between),
		.y_out(y_between)
	);

	sqrt_minor_stage1 #(
		.M_MASK(M_MASK)
	) u_mu1 (
		.clk(clk),
		.stall_in(stall_in),
		.stall_out(stall_out_m2),
		.valid_in(valid_between),
		.x_in(x_between),
		.y_in(y_between),
		.valid_out(valid_out),
		.x_out(x_out),
		.y_out(y_out),
		.start_sub(start_sub),
		.done_sub(done_sub),
		.x_sub_arg(x_sub_arg),
		.b_sub_arg(b_sub_arg),
		.x_sub_res(x_sub_res)
	);
endmodule

module shift_registers_queue
#(
	parameter int REG_WIDTH,
	parameter int Q_LENGTH
)
(
	input wire clk,
	input wire reset,
	input wire insert,
	input wire request,
	input wire [REG_WIDTH-1:0] data_in,
	output reg [REG_WIDTH-1:0] data_out
);
	reg [REG_WIDTH-1:0] queue [0:Q_LENGTH-1], queue_next [0:Q_LENGTH-1];
	int size, size_next;
	bit full, empty;

	assign full = (size == Q_LENGTH);
	assign empty = (size == 0);

	always @* begin
		data_out = {REG_WIDTH{1'b0}};
		size_next = size;
		queue_next = queue;

		case ({request, insert})
			2'b00: begin
				// do nothing
			end
			2'b01: begin
				if (!full) begin
					for (int k = Q_LENGTH - 1; k > 0; k--) begin
						queue_next[k] = queue[k - 1];
					end
					queue_next[0] = data_in;
					size_next = size + 1;
				end
			end
			2'b10: begin
				if (!empty) begin
					queue_next[size - 1] = {REG_WIDTH{1'b0}};
					data_out = queue[size - 1];
					size_next = size - 1;
				end
			end
			2'b11: begin
				if (!empty) begin
					for (int k = Q_LENGTH - 1; k > 0; k--) begin
						queue_next[k] = queue[k - 1];
					end
					queue_next[0] = data_in;
					data_out = queue[size - 1];
				end else begin
					data_out = data_in;
				end
			end
		endcase
	end

	always @(posedge clk, posedge reset) begin
		if (reset) begin
			size <= 0;
			for (int i = 0; i < Q_LENGTH; i++) begin
				queue[i] <= '0;
			end
		end else begin
			size <= size_next;
			queue <= queue_next;
		end
	end
endmodule

module square_root_pipelined (
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] x,
	output reg [15:0] y,

	output bit start_sub,
	input wire done_sub,
	output reg [15:0] x_sub_arg,
	output reg [15:0] b_sub_arg,
	input reg [15:0] x_sub_res,
	input wire [2:0] stage_idx_in,
	output bit [2:0] stage_idx_out,
	
	input wire stall_in,
	output wire stall_out
);
	reg valid_bus [0:8];
	reg [15:0] x_bus [0:8];
	reg [15:0] y_bus [0:8];
	bit stall_bus [0:8];
	bit stall_down [0:8];

	reg stage_start_sub [0:7];
	bit stage_idx_queued [0:7], next_stage_idx_queued [0:7];
	bit stage_done_sub [0:7], stage_done_sub_next [0:7];
	reg [15:0] stage_sub_result [0:7], stage_sub_result_next [0:7];
	reg [15:0] stage_x_arg [0:7];
	reg [15:0] stage_b_arg [0:7];
	int stage_idx_out_next;

	assign valid_bus[0] = start;
	assign x_bus[0] = x;
	assign y_bus[0] = 16'b0;
	assign stall_out = stall_down[0];

	always @* begin
		stall_down[8] = stall_in;
		for (int k = 7; k >= 0; k--) begin
			stall_down[k] = stall_bus[k] | stall_down[k + 1];
		end
		done = valid_bus[8];
		y = valid_bus[8] ? y_bus[8] : 16'b0;
	end

	// enqueueing the arguments for summator
	always @* begin
		next_stage_idx_queued = stage_idx_queued;
		stage_sub_result_next = stage_sub_result;
		stage_done_sub_next = stage_done_sub;
		stage_idx_out_next = -1;
		stage_idx_out = 3'b0;
		start_sub = 1'b0;
		x_sub_arg = 16'b0;
		b_sub_arg = 16'b0;

		for (int k = 0; k < 8; k++) begin
			if (!stage_idx_queued[k] && stage_start_sub[k]) begin
				next_stage_idx_queued[k] = 1'b1;
				stage_done_sub_next[k] = 1'b0;
			end
			if (stage_idx_queued[k]) begin
				stage_idx_out_next = k;
			end
		end
		if (stage_idx_out_next != -1) begin
			stage_idx_out = stage_idx_out_next;
			next_stage_idx_queued[stage_idx_out] = 1'b0;
			start_sub = 1'b1;
			x_sub_arg = stage_x_arg[stage_idx_out];
			b_sub_arg = stage_b_arg[stage_idx_out];
		end

		if (done_sub) begin
			stage_done_sub_next[stage_idx_in] = 1'b1;
			stage_sub_result_next[stage_idx_in] = x_sub_res;
		end
	end

	always @(posedge clk) begin
		stage_idx_queued <= next_stage_idx_queued;
		stage_done_sub <= stage_done_sub_next;
		stage_sub_result <= stage_sub_result_next;
	end

	genvar i;
	generate
		for (i = 0; i < 8; i++) begin : gen_major_stages_sqrt
			localparam reg [15:0] CUR_MASK = 16'h0001 << (14 - 2 * i);

			sqrt_major_stage #(
				.M_MASK(CUR_MASK)
			) u_major (
				.clk(clk),
				.stall_in(stall_down[i + 1]),
				.stall_out(stall_bus[i]),
				.valid_in(valid_bus[i]),
				.x_in(x_bus[i]),
				.y_in(y_bus[i]),
				.valid_out(valid_bus[i + 1]),
				.x_out(x_bus[i + 1]),
				.y_out(y_bus[i + 1]),
				.start_sub(stage_start_sub[i]),
				.done_sub(stage_done_sub[i]),
				.x_sub_arg(stage_x_arg[i]),
				.b_sub_arg(stage_b_arg[i]),
				.x_sub_res(stage_sub_result[i])
			);
		end
	endgenerate
endmodule

module cbrt_minor_stage0 (
	input reg clk,
	input bit stall_in,
	output bit stall_out,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	input reg [31:0] b_buf_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output reg [31:0] b_buf_out
);
	reg [15:0] x_out_next, y_out_next;
	reg [31:0] b_buf_next;
	bit valid_out_next;

	always @* begin
		stall_out = 0;
		valid_out_next = 0;
		x_out_next = 0;
		y_out_next = 0;
		b_buf_next = 0;

		if (valid_in) begin
			valid_out_next = valid_in;
			x_out_next = x_in;
			y_out_next = y_in << 1;
			b_buf_next = b_buf_in;
		end
	end

	always @(posedge clk) begin
		if (!stall_in) begin
			valid_out <= valid_out_next;
			x_out <= x_out_next;
			y_out <= y_out_next;
			b_buf_out <= b_buf_next;
		end
	end
endmodule

module cbrt_minor_stage1 (
	input reg clk,
	input bit stall_in,
	output bit stall_out,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	input reg [31:0] b_buf_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output reg [31:0] b_buf_out,
	output bit start_mul,
	input wire done_mul,
	output reg [15:0] a_mul_arg,
	output reg [15:0] b_mul_arg,
	input reg [31:0] c_mul_res
);
	typedef enum bit {
		IDLE,
		WAIT
	} state_t;

	state_t state, state_next;

	reg [15:0] next_x_out, next_y_out;
	reg [31:0] next_b_buf;
	bit next_valid_out;

	always @* begin
		state_next = state;
		a_mul_arg = 16'd3;
		b_mul_arg = y_in;
		next_x_out = 16'b0;
		next_y_out = 16'b0;
		next_b_buf = 32'b0;
		next_valid_out = 1'b0;
		start_mul = 1'b0;
		stall_out = 1'b0;

		case (state)
			IDLE: begin
				if (!stall_in & valid_in) begin
					stall_out = 1'b1;
					start_mul = 1'b1;
					state_next = WAIT;
				end
			end

			WAIT: begin
				stall_out = 1'b1;
				if (done_mul) begin
					stall_out = 1'b0;
					next_x_out = x_in;
					next_y_out = y_in;
					next_b_buf = c_mul_res;
					next_valid_out = valid_in;
					state_next = IDLE;
				end
			end

			default: state_next = IDLE;
		endcase
	end

	always @(posedge clk) begin
		if (!stall_in) begin
			state <= state_next;
			valid_out <= next_valid_out;
			x_out <= next_x_out;
			y_out <= next_y_out;
			b_buf_out <= next_b_buf;
		end
	end
endmodule

module cbrt_minor_stage2 (
	input reg clk,
	input bit stall_in,
	output bit stall_out,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	input reg [31:0] b_buf_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output reg [31:0] b_buf_out,
	output bit start_mul,
	input wire done_mul,
	output reg [15:0] a_mul_arg,
	output reg [15:0] b_mul_arg,
	input reg [31:0] c_mul_res
);
	typedef enum bit {
		IDLE,
		WAIT
	} state_t;

	state_t state, state_next;

	reg [15:0] next_x_out, next_y_out;
	reg [31:0] next_b_buf;
	bit next_valid_out;

	always @* begin
		state_next = state;
		a_mul_arg = y_in + 16'd1;
		b_mul_arg = b_buf_in[15:0];
		next_x_out = 16'b0;
		next_y_out = 16'b0;
		next_b_buf = 32'b0;
		next_valid_out = 1'b0;
		start_mul = 1'b0;
		stall_out = 1'b0;

		case (state)
			IDLE: begin
				if (!stall_in & valid_in) begin
					stall_out = 1'b1;
					start_mul = 1'b1;
					state_next = WAIT;
				end
			end

			WAIT: begin
				stall_out = 1'b1;
				if (done_mul) begin
					stall_out = 1'b0;
					next_x_out = x_in;
					next_y_out = y_in;
					next_b_buf = c_mul_res;
					next_valid_out = valid_in;
					state_next = IDLE;
				end
			end

			default: state_next = IDLE;
		endcase
	end

	always @(posedge clk) begin
		if (!stall_in) begin
			state <= state_next;
			valid_out <= next_valid_out;
			x_out <= next_x_out;
			y_out <= next_y_out;
			b_buf_out <= next_b_buf;
		end
	end
endmodule

module cbrt_minor_stage3 #(
	parameter int S_VAL
) (
	input reg clk,
	input bit stall_in,
	output bit stall_out,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	input reg [31:0] b_buf_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output reg [31:0] b_buf_out,
	output bit start_sub,
	input wire done_sub,
	output reg [15:0] x_sub_arg,
	output reg [15:0] b_sub_arg,
	input reg [15:0] x_sub_res
);
	typedef enum bit {
		IDLE,
		WAIT
	} state_t;

	state_t state, state_next;

	reg [15:0] next_x_out, next_y_out;
	reg [31:0] next_b_buf, b_shifted;
	bit next_valid_out, need_sub;

	assign b_shifted = (b_buf_in + 32'd1) << S_VAL;
	assign need_sub = x_in >= b_shifted;

	always @* begin
		state_next = state;
		start_sub = 1'b0;
		next_valid_out = 1'b0;
		next_x_out = 16'b0;
		next_y_out = 16'b0;
		next_b_buf = 32'b0;
		x_sub_arg = x_in;
		b_sub_arg = -b_shifted[15:0];

		case (state)
			IDLE: begin
				if (!stall_in & valid_in) begin
					if (need_sub) begin
						stall_out = 1'b1;
						start_sub = 1'b1;
						state_next = WAIT;
					end else begin
						next_x_out = x_in;
						next_y_out = y_in;
						next_b_buf = b_buf_in;
						next_valid_out = valid_in;
					end
				end
			end

			WAIT: begin
				stall_out = 1'b1;
				if (done_sub) begin
					stall_out = 1'b0;
					next_x_out = x_sub_res;
					next_y_out = y_in + 16'd1;
					next_b_buf = b_buf_in;
					next_valid_out = valid_in;
					state_next = IDLE;
				end
			end

			default: state_next = IDLE;
		endcase
	end

	always @(posedge clk) begin
		if (!stall_in) begin
			state <= state_next;
			valid_out <= next_valid_out;
			x_out <= next_x_out;
			y_out <= next_y_out;
			b_buf_out <= next_b_buf;
		end
	end
endmodule

module cbrt_major_stage #(
	parameter int S_VAL
) (
	input reg clk,
	input bit stall_in,
	output bit stall_out,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output bit start_sub,
	input wire done_sub,
	output reg [15:0] x_sub_arg,
	output reg [15:0] b_sub_arg,
	input reg [15:0] x_sub_res,
	output logic [0:1] start_mul,
	input logic [0:1] done_mul,
	output logic [0:1][15:0] a_mul_arg,
	output logic [0:1][15:0] b_mul_arg,
	input logic [0:1][31:0] c_mul_res
);
	bit stall_bus [0:4];
	bit stall_down [0:4];
	bit valid_bus [0:4];
	reg [15:0] x_bus [0:4];
	reg [15:0] y_bus [0:4];
	reg [31:0] b_buf_bus [0:4];

	assign valid_bus[0] = valid_in;
	assign x_bus[0] = x_in;
	assign y_bus[0] = y_in;
	assign b_buf_bus[0] = 32'b0;
	assign valid_out = valid_bus[4];
	assign x_out = x_bus[4];
	assign y_out = y_bus[4];
	assign stall_out = stall_down[0];

	always @* begin
		stall_down[4] = stall_in;
		for (int k = 3; k >= 0; k--) begin
			stall_down[k] = stall_bus[k] | stall_down[k + 1];
		end
	end

	cbrt_minor_stage0 u_mu0 (
		.clk(clk),
		.stall_in(stall_down[1]),
		.stall_out(stall_bus[0]),
		.valid_in(valid_bus[0]),
		.x_in(x_bus[0]),
		.y_in(y_bus[0]),
		.b_buf_in(b_buf_bus[0]),
		.valid_out(valid_bus[1]),
		.x_out(x_bus[1]),
		.y_out(y_bus[1]),
		.b_buf_out(b_buf_bus[1])
	);

	cbrt_minor_stage1 u_mu1 (
		.clk(clk),
		.stall_in(stall_down[2]),
		.stall_out(stall_bus[1]),
		.valid_in(valid_bus[1]),
		.x_in(x_bus[1]),
		.y_in(y_bus[1]),
		.b_buf_in(b_buf_bus[1]),
		.valid_out(valid_bus[2]),
		.x_out(x_bus[2]),
		.y_out(y_bus[2]),
		.b_buf_out(b_buf_bus[2]),
		.start_mul(start_mul[0]),
		.done_mul(done_mul[0]),
		.a_mul_arg(a_mul_arg[0]),
		.b_mul_arg(b_mul_arg[0]),
		.c_mul_res(c_mul_res[0])
	);

	cbrt_minor_stage2 u_mu2 (
		.clk(clk),
		.stall_in(stall_down[3]),
		.stall_out(stall_bus[2]),
		.valid_in(valid_bus[2]),
		.x_in(x_bus[2]),
		.y_in(y_bus[2]),
		.b_buf_in(b_buf_bus[2]),
		.valid_out(valid_bus[3]),
		.x_out(x_bus[3]),
		.y_out(y_bus[3]),
		.b_buf_out(b_buf_bus[3]),
		.start_mul(start_mul[1]),
		.done_mul(done_mul[1]),
		.a_mul_arg(a_mul_arg[1]),
		.b_mul_arg(b_mul_arg[1]),
		.c_mul_res(c_mul_res[1])
	);

	cbrt_minor_stage3 #(
		.S_VAL(S_VAL)
	) u_mu3 (
		.clk(clk),
		.stall_in(stall_down[4]),
		.stall_out(stall_bus[3]),
		.valid_in(valid_bus[3]),
		.x_in(x_bus[3]),
		.y_in(y_bus[3]),
		.b_buf_in(b_buf_bus[3]),
		.valid_out(valid_bus[4]),
		.x_out(x_bus[4]),
		.y_out(y_bus[4]),
		.b_buf_out(b_buf_bus[4]),
		.start_sub(start_sub),
		.done_sub(done_sub),
		.x_sub_arg(x_sub_arg),
		.b_sub_arg(b_sub_arg),
		.x_sub_res(x_sub_res)
	);
endmodule

module cubic_root_stage (
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] x,
	output reg [15:0] y,

	output logic [0:5] start_sub,
	input logic [0:5] done_sub,
	output logic [0:5][15:0] x_sub_arg,
	output logic [0:5][15:0] b_sub_arg,
	input logic [0:5][15:0] x_sub_res,

	output logic [0:11] start_mul,
	input logic [0:11] done_mul,
	output logic [0:11][15:0] a_mul_arg,
	output logic [0:11][15:0] b_mul_arg,
	input logic [0:11][31:0] c_mul_res,

	input wire stall_in,
	output wire stall_out
);
	bit stall_bus [0:6];
	bit stall_down [0:6];
	bit valid_bus [0:6];
	reg [15:0] x_bus [0:6];
	reg [15:0] y_bus [0:6];
	reg [31:0] b_buf_bus [0:6];

	assign valid_bus[0] = start;
	assign x_bus[0] = x;
	assign y_bus[0] = 16'b0;
	assign b_buf_bus[0] = 32'b0;
	assign done = valid_bus[6];
	assign y = y_bus[6];
	assign stall_out = stall_down[0];

	always @* begin
		stall_down[6] = stall_in;
		for (int k = 3; k >= 0; k--) begin
			stall_down[k] = stall_bus[k] | stall_down[k + 1];
		end
	end

	genvar i;
	generate
		for (i = 0; i < 6; i++) begin : gen_major_stages_cbrt
			localparam int CUR_S = 15 - 3 * i;

			cbrt_major_stage #(
				.S_VAL(CUR_S)
			) u_major (
				.clk(clk),
				.stall_in(stall_bus[i+1]),
				.stall_out(stall_bus[i]),
				.valid_in(valid_bus[i]),
				.x_in(x_bus[i]),
				.y_in(y_bus[i]),
				.valid_out(valid_bus[i+1]),
				.x_out(x_bus[i+1]),
				.y_out(y_bus[i+1]),
				.start_sub(start_sub[i]),
				.done_sub(done_sub[i]),
				.x_sub_arg(x_sub_arg[i]),
				.b_sub_arg(b_sub_arg[i]),
				.x_sub_res(x_sub_res[i]),
				.start_mul({start_mul[2*i], start_mul[2*i+1]}),
				.done_mul({done_mul[2*i], done_mul[2*i+1]}),
				.a_mul_arg({a_mul_arg[2*i], a_mul_arg[2*i+1]}),
				.b_mul_arg({b_mul_arg[2*i], b_mul_arg[2*i+1]}),
				.c_mul_res({c_mul_res[2*i], c_mul_res[2*i+1]})
			);
		end
	endgenerate
endmodule

module cubic_root_pipelined (
	input wire clk,
	input wire start,
	input wire reset,
	output bit done,
	input reg [15:0] x,
	output reg [15:0] y,

	output wire stall_out
);
	bit start_sub, done_sub;
	bit start_mul, done_mul;

	reg [15:0] a_sub, b_sub, c_sub;
	reg [2:0] num_sub_qhead, num_sub_qtail;

	reg [15:0] a_mul, b_mul;
	reg [31:0] c_mul;
	reg [3:0] num_mul_qhead, num_mul_qtail;

	logic [0:5] stage_start_sub;
	logic [0:5] sub_queued_bus, sub_queued_bus_next;
	logic [0:5] done_sub_bus, done_sub_bus_next;
	logic [0:5][15:0] sub_result_bus, sub_result_bus_next;
	logic [0:5][15:0] stage_x_arg;
	logic [0:5][15:0] stage_b_arg;
	int sub_idx_out_next;

	logic [0:11] stage_start_mul;
	logic [0:11] mul_queued_bus, mul_queued_bus_next;
	logic [0:11] done_mul_bus, done_mul_bus_next;
	logic [0:11][31:0] mul_result_bus, mul_result_bus_next;
	logic [0:11][15:0] stage_a_mul;
	logic [0:11][15:0] stage_b_mul;
	int mul_idx_out_next;

	// enqueueing the arguments for summator
	always @* begin
		sub_queued_bus_next = sub_queued_bus;
		sub_result_bus_next = sub_result_bus;
		done_sub_bus_next = done_sub_bus;
		sub_idx_out_next = -1;
		num_sub_qhead = 3'b0;
		start_sub = 1'b0;
		a_sub = 16'b0;
		b_sub = 16'b0;

		for (int k = 0; k < 6; k++) begin
			if (!sub_queued_bus[k] && stage_start_sub[k]) begin
				sub_queued_bus_next[k] = 1'b1;
				done_sub_bus_next[k] = 1'b0;
			end
			if (sub_queued_bus[k]) begin
				sub_idx_out_next = k;
			end
		end
		if (sub_idx_out_next != -1) begin
			num_sub_qhead = sub_idx_out_next;
			sub_queued_bus_next[num_sub_qhead] = 1'b0;
			start_sub = 1'b1;
			a_sub = stage_x_arg[num_sub_qhead];
			b_sub = stage_b_arg[num_sub_qhead];
		end

		if (done_sub) begin
			done_sub_bus_next[num_sub_qtail] = 1'b1;
			sub_result_bus_next[num_sub_qtail] = c_sub;
		end
	end

	// enqueueing the arguments for multiplier
	always @* begin
		mul_queued_bus_next = mul_queued_bus;
		mul_result_bus_next = mul_result_bus;
		done_mul_bus_next = done_mul_bus;
		mul_idx_out_next = -1;
		num_mul_qhead = 3'b0;
		start_mul = 1'b0;
		a_mul = 16'b0;
		b_mul = 16'b0;

		for (int k = 0; k < 12; k++) begin
			if (!mul_queued_bus[k] && stage_start_mul[k]) begin
				mul_queued_bus_next[k] = 1'b1;
				done_mul_bus_next[k] = 1'b0;
			end
			if (mul_queued_bus[k]) begin
				mul_idx_out_next = k;
			end
		end
		if (mul_idx_out_next != -1) begin
			num_mul_qhead = mul_idx_out_next;
			mul_queued_bus_next[num_mul_qhead] = 1'b0;
			start_mul = 1'b1;
			a_mul = stage_a_mul[num_mul_qhead];
			b_mul = stage_b_mul[num_mul_qhead];
		end

		if (done_mul) begin
			done_mul_bus_next[num_mul_qtail] = 1'b1;
			mul_result_bus_next[num_mul_qtail] = c_mul;
		end
	end

	always @(posedge clk, posedge reset) begin
		if (reset) begin
			sub_queued_bus <= 6'b0;
			done_sub_bus <= 6'b0;
			sub_result_bus <= '{6{16'b0}};

			mul_queued_bus <= 12'b0;
			done_mul_bus <= 12'b0;
			mul_result_bus <= '{12{32'b0}};
		end else begin
			sub_queued_bus <= sub_queued_bus_next;
			done_sub_bus <= done_sub_bus_next;
			sub_result_bus <= sub_result_bus_next;

			mul_queued_bus <= mul_queued_bus_next;
			done_mul_bus <= done_mul_bus_next;
			mul_result_bus <= mul_result_bus_next;
		end
	end
	
	cubic_root_stage cbrt_instance(
		.clk(clk),
		.start(start),
		.done(done),
		.x(x), .y(y),
		
		.start_sub(stage_start_sub), .done_sub(done_sub_bus),
		.x_sub_arg(stage_x_arg), .b_sub_arg(stage_b_arg),
		.x_sub_res(sub_result_bus),
		
		.start_mul(stage_start_mul), .done_mul(done_mul_bus),
		.a_mul_arg(stage_a_mul), .b_mul_arg(stage_b_mul),
		.c_mul_res(mul_result_bus),

		.stall_in(1'b0),
		.stall_out(stall_out)
	);

	shift_registers_queue #(
		.REG_WIDTH(3),
		.Q_LENGTH(6)
	) num_sub_queue (
		.clk(clk),
		.reset(reset),
		.insert(start_sub),
		.request(done_sub),
		.data_in(num_sub_qhead),
		.data_out(num_sub_qtail)
	);

	shift_registers_queue #(
		.REG_WIDTH(4),
		.Q_LENGTH(12)
	) num_mul_queue (
		.clk(clk),
		.reset(reset),
		.insert(start_mul),
		.request(done_mul),
		.data_in(num_mul_qhead),
		.data_out(num_mul_qtail)
	);

	summator_pipelined sum_instance(
		.clk(clk),
		.start(start_sub),
		.done(done_sub),
		.a(a_sub), .b(b_sub),
		.c(c_sub)
	);
	
	multiplier_pipelined mul_instance(
		.clk(clk),
		.start(start_mul),
		.done(done_mul),
		.a(a_mul), .b(b_mul),
		.c(c_mul)
	);
endmodule

module function_roots_wait_stage (
	input wire clk,
	input wire valid_sqrt_in,
	input reg [15:0] res_sqrt_in,
	input wire valid_cbrt_in,
	input reg [15:0] res_cbrt_in,
	output bit valid_out,
	output reg [15:0] res_sqrt_out,
	output reg [15:0] res_cbrt_out
);
	bit valid_out_next;
	reg [15:0] res_sqrt_out_next, res_cbrt_out_next;

	always @* begin
		valid_out_next = 1'b0;
		res_sqrt_out_next = 16'b0;
		res_cbrt_out_next = 16'b0;

		if (valid_sqrt_in && valid_cbrt_in) begin
			valid_out_next = 1'b1;
			res_sqrt_out_next = res_sqrt_in;
			res_cbrt_out_next = res_cbrt_in;
		end
	end

	always @(posedge clk) begin
		valid_out <= valid_out_next;
		res_sqrt_out <= res_sqrt_out_next;
		res_cbrt_out <= res_cbrt_out_next;
	end
endmodule

// module function_result_pipelined (
// 	input wire clk,
// 	input wire start,
// 	input wire reset,
// 	output bit done,
// 	input reg [15:0] a,
// 	input reg [15:0] b,
// 	output reg [15:0] c,

// 	input wire stall_in,
// 	output wire stall_out
// );
// 	reg valid_bus [0:6];
// 	reg [15:0] x_bus [0:6];
// 	reg [15:0] y_bus [0:6];
// 	bit stall_bus [0:6];
// 	bit stall_down [0:6];

// 	// input wire [2:0] sub_idx_in,
// 	// output bit [2:0] sub_idx_out,

// 	// input logic [3:0] mul_idx_in,
// 	// output bit [3:0] mul_idx_out,

// 	reg stage_start_sub [0:5];
// 	bit sub_queued_bus [0:5], sub_queued_bus_next [0:5];
// 	bit done_sub_bus [0:5], done_sub_bus_next [0:5];
// 	reg [15:0] sub_result_bus [0:5], sub_result_bus_next [0:5];
// 	reg [15:0] stage_x_arg [0:5];
// 	reg [15:0] stage_b_arg [0:5];
// 	int sub_idx_out_next;

// 	wire stage_start_mul [0:11];
// 	bit mul_queued_bus [0:11], mul_queued_bus_next [0:11];
// 	bit done_mul_bus [0:11], done_mul_bus_next [0:11];
// 	reg [31:0] mul_result_bus [0:11], mul_result_bus_next [0:11];
// 	reg [15:0] stage_a_mul [0:11];
// 	reg [15:0] stage_b_mul [0:11];
// 	int mul_idx_out_next;

// 	assign valid_bus[0] = start;
// 	assign x_bus[0] = x;
// 	assign y_bus[0] = 16'b0;
// 	assign stall_out = stall_down[0];

// 	always @* begin
// 		stall_down[6] = stall_in;
// 		for (int k = 5; k >= 0; k--) begin
// 			stall_down[k] = stall_bus[k] | stall_down[k + 1];
// 		end
// 		done = valid_bus[6];
// 		y = valid_bus[6] ? y_bus[6] : 16'b0;
// 	end

// 	// enqueueing the arguments for summator
// 	always @* begin
// 		sub_queued_bus_next = sub_queued_bus;
// 		sub_result_bus_next = sub_result_bus;
// 		done_sub_bus_next = done_sub_bus;
// 		sub_idx_out_next = -1;
// 		sub_idx_out = 3'b0;
// 		start_sub = 1'b0;
// 		x_sub_arg = 16'b0;
// 		b_sub_arg = 16'b0;

// 		for (int k = 0; k < 6; k++) begin
// 			if (!sub_queued_bus[k] && stage_start_sub[k]) begin
// 				sub_queued_bus_next[k] = 1'b1;
// 				done_sub_bus_next[k] = 1'b0;
// 			end
// 			if (sub_queued_bus[k]) begin
// 				sub_idx_out_next = k;
// 			end
// 		end
// 		if (sub_idx_out_next != -1) begin
// 			sub_idx_out = sub_idx_out_next;
// 			sub_queued_bus_next[sub_idx_out] = 1'b0;
// 			start_sub = 1'b1;
// 			x_sub_arg = stage_x_arg[sub_idx_out];
// 			b_sub_arg = stage_b_arg[sub_idx_out];
// 		end

// 		if (done_sub) begin
// 			done_sub_bus_next[sub_idx_in] = 1'b1;
// 			sub_result_bus_next[sub_idx_in] = x_sub_res;
// 		end
// 	end

// 	// enqueueing the arguments for multiplier
// 	always @* begin
// 		mul_queued_bus_next = mul_queued_bus;
// 		mul_result_bus_next = mul_result_bus;
// 		done_mul_bus_next = done_mul_bus;
// 		mul_idx_out_next = -1;
// 		mul_idx_out = 3'b0;
// 		start_mul = 1'b0;
// 		a_mul_arg = 16'b0;
// 		b_mul_arg = 16'b0;

// 		for (int k = 0; k < 12; k++) begin
// 			if (!mul_queued_bus[k] && stage_start_mul[k]) begin
// 				mul_queued_bus_next[k] = 1'b1;
// 				done_mul_bus_next[k] = 1'b0;
// 			end
// 			if (mul_queued_bus[k]) begin
// 				mul_idx_out_next = k;
// 			end
// 		end
// 		if (mul_idx_out_next != -1) begin
// 			mul_idx_out = mul_idx_out_next;
// 			mul_queued_bus_next[mul_idx_out] = 1'b0;
// 			start_mul = 1'b1;
// 			a_mul_arg = stage_a_mul[mul_idx_out];
// 			b_mul_arg = stage_b_mul[mul_idx_out];
// 		end

// 		if (done_mul) begin
// 			done_mul_bus_next[mul_idx_in] = 1'b1;
// 			mul_result_bus_next[mul_idx_in] = c_mul_res;
// 		end
// 	end

// 	always @(posedge clk) begin
// 		sub_queued_bus <= sub_queued_bus_next;
// 		done_sub_bus <= done_sub_bus_next;
// 		sub_result_bus <= sub_result_bus_next;

// 		mul_queued_bus <= mul_queued_bus_next;
// 		done_mul_bus <= done_mul_bus_next;
// 		mul_result_bus <= mul_result_bus_next;
// 	end

// 	square_root_pipelined u_sqrt (
// 		.clk(clk),
// 		.start(),
// 		.done(),
// 		.x(),
// 		.y(),

// 		.start_sub(),
// 		.done_sub(),
// 		.x_sub_arg(),
// 		.b_sub_arg(),
// 		.x_sub_res(),
// 		.stage_idx_in(),
// 		.stage_idx_out(),

// 		.stall_in(),
// 		.stall_out()
// 	);

// 	cubic_root_pipelined u_cbrt (
// 		.clk(clk),
// 		.start(),
// 		.done(),
// 		.x(),
// 		.y(),

// 		.start_sub(),
// 		.done_sub(),
// 		.x_sub_arg(),
// 		.b_sub_arg(),
// 		.x_sub_res(),
// 		.sub_idx_in(),
// 		.sub_idx_out(),

// 		.start_mul(),
// 		.done_mul(),
// 		.a_mul_arg(),
// 		.b_mul_arg(),
// 		.c_mul_res(),
// 		.mul_idx_in(),
// 		.mul_idx_out(),

// 		.stall_in(),
// 		.stall_out()
// 	);

// 	function_roots_wait_stage u_wait (
// 		.clk(clk),
// 		.valid_sqrt_in(done_sqrt),
// 		.res_sqrt_in(y_sqrt_res),
// 		.valid_cbrt_in(done_cbrt),
// 		.res_cbrt_in(y_cbrt_res),
// 		.valid_out(valid_out),
// 		.res_sqrt_out(res_sqrt_out),
// 		.res_cbrt_out(res_cbrt_out)
// 	);

// 	shift_registers_queue #(
// 		.REG_WIDTH(16),
// 		.Q_LENGTH(14)
// 	) a_sum_queue_itself (
// 		.clk(clk),
// 		.reset(reset),
// 		.insert(),
// 		.request(),
// 		.data_in(),
// 		.data_out()
// 	);

// 	shift_registers_queue #(
// 		.REG_WIDTH(16),
// 		.Q_LENGTH(14)
// 	) b_sum_queue_itself (
// 		.clk(clk),
// 		.reset(reset),
// 		.insert(),
// 		.request(),
// 		.data_in(),
// 		.data_out()
// 	);

// 	shift_registers_queue #(
// 		.REG_WIDTH(4),
// 		.Q_LENGTH(14)
// 	) num_sum_queue (
// 		.clk(clk),
// 		.reset(reset),
// 		.insert(),
// 		.request(),
// 		.data_in(),
// 		.data_out()
// 	);

// 	shift_registers_queue #(
// 		.REG_WIDTH(16),
// 		.Q_LENGTH(12)
// 	) a_mul_queue_itself (
// 		.clk(clk),
// 		.reset(reset),
// 		.insert(),
// 		.request(),
// 		.data_in(),
// 		.data_out()
// 	);

// 	shift_registers_queue #(
// 		.REG_WIDTH(16),
// 		.Q_LENGTH(12)
// 	) b_mul_queue_itself (
// 		.clk(clk),
// 		.reset(reset),
// 		.insert(),
// 		.request(),
// 		.data_in(),
// 		.data_out()
// 	);

// 	shift_registers_queue #(
// 		.REG_WIDTH(4),
// 		.Q_LENGTH(12)
// 	) num_mul_queue (
// 		.clk(clk),
// 		.reset(reset),
// 		.insert(),
// 		.request(),
// 		.data_in(),
// 		.data_out()
// 	);

// 	multiplier_pipelined mul_instance (
// 		.clk(clk),
// 		.start(start_mul),
// 		.done(done_mul),
// 		.a(a_mul_arg),
// 		.b(b_mul_arg),
// 		.c(c_mul_res)
// 	);

// 	summator_pipelined add_instance (
// 		.clk(clk),
// 		.start(valid_out),
// 		.done(done),
// 		.a(res_sqrt_out),
// 		.b(res_cbrt_out),
// 		.c(c)
// 	);
// endmodule

module seg_indicator
(
	input wire clk,
	input reg [15:0] result,
	output reg [7:0] seg_sel,
	output reg [7:0] seg_data
);
	typedef enum bit [3:0] {
		HIGH_DIGIT,
		MID_DIGIT,
		LOW_DIGIT
	} state_t;
	
	state_t state, state_next;
	reg [3:0] current_digit;
	reg [15:0] div_counter = 0;
	wire mux_clk;
	
	assign mux_clk = div_counter[13];
	
	always @(posedge clk) begin
		div_counter <= div_counter + 16'd1;
	end
	
	always @(posedge mux_clk) begin
		state <= state_next;
	end
	
	always @* begin
		seg_sel = 8'b11111111;
		state_next = state;
		
		case (state)
			LOW_DIGIT: begin
				seg_sel = 8'b11111110;
				current_digit = 4'(result % 16'd10);
				state_next = MID_DIGIT;
			end
			
			MID_DIGIT: begin
				seg_sel = 8'b11111101;
				current_digit = 4'((result / 16'd10) % 16'd10);
				state_next = HIGH_DIGIT;
			end
			
			HIGH_DIGIT: begin
				seg_sel = 8'b11111011;
				current_digit = 4'((result / 16'd100) % 16'd10);
				state_next = LOW_DIGIT;
			end
			
			default: begin
				state_next = LOW_DIGIT;
			end
		endcase
	end
	
	decode_digit decoder(
		.digit(current_digit),
		.seg_data(seg_data)
	);
endmodule

module decode_digit
(
	input reg [3:0] digit,
	output reg [7:0] seg_data
);
	always @* begin
		case (digit)
			4'd0: seg_data = 8'b1100_0000;
			4'd1: seg_data = 8'b1111_1001;
			4'd2: seg_data = 8'b1010_0100;
			4'd3: seg_data = 8'b1011_0000;
			4'd4: seg_data = 8'b1001_1001;
			4'd5: seg_data = 8'b1001_0010;
			4'd6: seg_data = 8'b1000_0010;
			4'd7: seg_data = 8'b1111_1000;
			4'd8: seg_data = 8'b1000_0000;
			4'd9: seg_data = 8'b1001_0000;
			default: seg_data = 8'b11111111;
		endcase
	end
endmodule