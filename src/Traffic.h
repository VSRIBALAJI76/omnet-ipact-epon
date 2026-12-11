#ifndef TRAFFIC_H  //If TRAFFIC_H has not been defined yet and is also called an include guard.
#define TRAFFIC_H

#include <omnetpp.h>
using namespace omnetpp;

class ParetoOnOffSource
{
  private:              //these variables are accessible directly only from member functions of this class.
    double alpha;
    double offeredLoad;
    double minPktSize;
    double maxPktSize;
    cRNG *rng;

  public:               //can be accessed by other parts of the program
    ParetoOnOffSource(double alpha_, double rd_, double offeredLoad_, // constructor declaration
                       double minPkt_, double maxPkt_, cRNG *rng_);
    int nextBurstPackets();
    double nextPacketSize();
    simtime_t nextOffDuration(double meanOnDuration);
};

#endif
