// Backwards dynamic program for the game 1 rules in ../specs/Rules.antt.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <vector>

constexpr int N = 8 * 5 * 256 * 32 * 2;
constexpr int finish = 24832;
// Action bit 0 is gas, bit 1 is left. State bit 0 is the previous left sample.
int next_state[N][4];

int id(int phase, int gear, int speed, int tach, int clutch) {
  return (((phase * 5 + gear) * 256 + speed) * 32 + tach) * 2 + clutch;
}

int step(int phase, int gear, int speed, int tach, int clutch, int gas, int held) {
  int drive = clutch ? 0 : gear;
  int period = drive <= 1 ? 1 : 1 << (drive - 1);
  int rate = drive ? 1 : 3;
  if ((phase + 1) % period == 0)
    tach = gas ? tach + rate : std::max(0, tach - rate);
  if (tach >= 32) return -1;
  if (drive) {
    int top = period * tach + (tach >= 20 ? period / 2 : 0);
    if (speed + 16 <= top) --tach;
    speed += speed < top ? 2 : speed > top ? -1 : 0;
  }
  if (clutch && !held && gear < 4) ++gear;
  return id((phase + 1) % 8, gear, speed, tach, held);
}

// Each row is a restriction on the remaining inputs. 'advance' returns the
// row to use next, or -1 if the input is forbidden. Speed is paid before
// the engine can blow, so even a blow on the last turn counts here.
template<class Rule>
int best(int row, bool count_initial_pull, Rule advance) {
  using Table = std::vector<std::vector<uint16_t>>;
  Table prev(row + 1, std::vector<uint16_t>(N)), curr = prev;
  for (int n = 1; n <= 167; ++n) {
    for (int b = 0; b <= row; ++b) {
      for (int i = 0; i < N; ++i) {
        int far = 0;
        for (int a = 0; a < 4; ++a) {
          int j = next_state[i][a], r = advance(b, i & 1, a, n);
          if (j >= 0 && r >= 0) far = std::max<int>(far, prev[r][j]);
        }
        curr[b][i] = ((i >> 6) & 255) + far;
      }
    }
    prev.swap(curr);
  }
  int far = 0;
  for (int f = 0; f < 8; ++f)
    for (int t = 0; t < 32; ++t)
      for (int c = 0; c < 2; ++c)
        far = std::max<int>(far, prev[row - (count_initial_pull && c)][id(f,0,0,t,c)]);
  return far;
}

int main() {
  for (int f = 0; f < 8; ++f)
    for (int g = 0; g < 5; ++g)
      for (int s = 0; s < 256; ++s)
        for (int t = 0; t < 32; ++t)
          for (int c = 0; c < 2; ++c)
            for (int a = 0; a < 4; ++a)
              next_state[id(f,g,s,t,c)][a] = step(f,g,s,t,c,a&1,a>>1);

  // Row b allows b more pulls. Holding left at launch costs one.
  int eight = best(8, true, [](int b, int clutch, int a, int) {
    return b - (!clutch && (a >> 1));
  });
  // Row 1 can start the gas at any time. Row 0 must keep it on.
  // This includes never pressing gas at all.
  int unbroken = best(1, false, [](int free, int, int a, int) {
    return (a & 1) ? 0 : free ? 1 : -1;
  });
  printf("Eight pulls: %d\nNo gas release: %d\n", eight, unbroken);

  // Try all four fixed endings, including letting go of both controls.
  for (int tail : {15, 16, 33, 34}) {
    int far = 0;
    for (int held = 0; held < (tail <= 16 ? 1 : 4); ++held) {
      far = std::max(far, best(0, false, [tail, held](int, int, int a, int n) {
        return n <= tail && a != held ? -1 : 0;
      }));
    }
    printf("%s for %d turns: %d\n", tail <= 16 ? "Hands off" : "Fixed inputs", tail, far);
    if ((far >= finish) != (tail == 15 || tail == 33)) return 1;
  }
  return eight >= finish || unbroken >= finish;
}
