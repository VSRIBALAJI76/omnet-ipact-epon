#include "Traffic.h"
#include <cmath>

ParetoOnOffSource::ParetoOnOffSource(double alpha_, double rd_, double offeredLoad_,
                                      double minPkt_, double maxPkt_, cRNG *rng_)
    : alpha(alpha_), offeredLoad(offeredLoad_),
      minPktSize(minPkt_), maxPktSize(maxPkt_), rng(rng_)
{
}

int ParetoOnOffSource::nextBurstPackets()
{
    double u = rng->doubleRand();
    if (u >= 1.0) u = 0.999999;
    double x = pow(1.0 - u, -1.0 / alpha);
    int n = (int)ceil(x);
    if (n < 1) n = 1;
    return n;
}

double ParetoOnOffSource::nextPacketSize()
{
    double u = rng->doubleRand();
    return minPktSize + u * (maxPktSize - minPktSize);
}

simtime_t ParetoOnOffSource::nextOffDuration(double meanOnDuration)
{
    double meanOff = meanOnDuration * (1.0 - offeredLoad) / offeredLoad;
    double minOff = meanOff * (alpha - 1.0) / alpha;
    double u = rng->doubleRand();
    if (u >= 1.0) u = 0.999999;
    double x = minOff * pow(1.0 - u, -1.0 / alpha);
    return SimTime(x);
}
