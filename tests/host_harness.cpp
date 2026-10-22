// host_harness.cpp : runs the firmware's detector.h on a desktop CPU.
// Reads a CSV of samples (gas_mV,force_mV,temp_C per line, header optional)
// on stdin and writes state,S,z_gas,z_force,z_temp per line on stdout.
// Build: g++ -O2 -std=c++17 -I../firmware/sentinel host_harness.cpp -o host_harness
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "detector.h"

int main(int argc, char** argv) {
  // argv[1] == "v1" runs the original synopsis specification
  bool v1 = (argc > 1 && std::strcmp(argv[1], "v1") == 0);
  sentinel::Detector d(v1 ? sentinel::Params::v1() : sentinel::Params());
  char line[256];
  std::printf("state,S,z_gas,z_force,z_temp\n");
  while (std::fgets(line, sizeof(line), stdin)) {
    double x[3];
    if (std::sscanf(line, "%lf,%lf,%lf", &x[0], &x[1], &x[2]) != 3) continue;   // skips header
    d.step(x);
    std::printf("%d,%.17g,%.17g,%.17g,%.17g\n", (int)d.state(), d.score(), d.channel(0).z,
                d.channel(1).z, d.channel(2).z);
  }
  return 0;
}
