FW = ../firmware/phase2_breadboard

test: test_bench
	./test_bench

test_bench: test_bench.cpp sim.h $(wildcard $(FW)/*.h) $(FW)/bench.cpp
	$(CXX) -std=c++17 -O2 -Wall -Wextra -o $@ test_bench.cpp $(FW)/bench.cpp

clean:
	rm -f test_bench

.PHONY: test clean
