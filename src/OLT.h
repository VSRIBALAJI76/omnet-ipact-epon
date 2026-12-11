#ifndef __OLT_H
#define __OLT_H

#include <omnetpp.h>
#include <vector>
#include <algorithm>
#include "ipact_m.h"

using namespace omnetpp;

enum ServiceType { SVC_FIXED, SVC_LIMITED, SVC_CONST_CREDIT, SVC_LINEAR_CREDIT, SVC_ELASTIC };

class OLT : public cSimpleModule
{
  private:
    int numONUs;
    double ruRate;
    long wMax;
    simtime_t guardTime;
    double creditConst;
    double creditFactor;
    ServiceType service;

    std::vector<simtime_t> rtt;
    std::vector<long> lastQueueBytes;
    std::vector<long> recentGrants;
    std::vector<simtime_t> grantSentTime;
    std::vector<long> grantSentWs;
    simtime_t channelBusyUntil;

  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    void handleRequest(Request *req);
    long computeGrant(int onuId, long requested);
    void sendGrantTo(int onuId, long ws);
};

#endif
