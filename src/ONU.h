#ifndef __ONU_H
#define __ONU_H

#include <omnetpp.h>
#include <deque>
#include <vector>
#include "ipact_m.h"
#include "Traffic.h"

using namespace omnetpp;

struct PktInfo {
    simtime_t genTime;
    long size;
};

struct SubStream {
    bool on;
    int pktsRemaining;
    cMessage *timer;
};

class ONU : public cSimpleModule
{
  private:
    int onuId;
    double rdRate;
    double ruRate;
    long bufferBytes;
    double offeredLoad;
    double paretoAlpha;
    double minPkt, maxPkt;
    double meanOnDurationSec;
    int numSubSources;

    std::deque<PktInfo> queue_;
    long queueBytes;

    ParetoOnOffSource *traffic;
    std::vector<SubStream> subs;

    double delaySum;
    long delayCount;
    double queueAreaSum;
    simtime_t lastUpdateTime;
    long droppedBytes;
    simtime_t statsStartTime;

  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;
    void scheduleNextBurstEvent(int subIdx);
    void updateQueueArea();
    void enqueuePacket(long size);
    bool statsActive();
};

#endif
