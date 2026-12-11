#include "OLT.h"

Define_Module(OLT);

void OLT::initialize()
{
    numONUs = getParentModule()->par("numONUs");
    ruRate = par("ruRate").doubleValue();
    wMax = par("wMax").intValue();
    guardTime = par("guardTime").doubleValue();
    creditConst = par("creditConst").doubleValue();
    creditFactor = par("creditFactor").doubleValue();

    std::string svc = par("service").stdstringValue();
    if (svc == "fixed") service = SVC_FIXED;
    else if (svc == "limited") service = SVC_LIMITED;
    else if (svc == "constcredit") service = SVC_CONST_CREDIT;
    else if (svc == "linearcredit") service = SVC_LINEAR_CREDIT;
    else service = SVC_ELASTIC;

    rtt.assign(numONUs, SimTime(150, SIMTIME_US));
    lastQueueBytes.assign(numONUs, 0);
    recentGrants.assign(numONUs, 0);
    grantSentTime.assign(numONUs, SIMTIME_ZERO);
    grantSentWs.assign(numONUs, 0);
    channelBusyUntil = SIMTIME_ZERO;

    for (int i = 0; i < numONUs; i++) {
        Grant *g = new Grant("grant");
        g->setOnuId(i);
        g->setGrantBytes(0);
        g->setByteLength(4);
        grantSentTime[i] = simTime() + i * guardTime;
        grantSentWs[i] = 0;
        sendDelayed(g, i * guardTime, "toONU", i);
    }
}

long OLT::computeGrant(int onuId, long requested)
{
    long ws = 0;
    switch (service) {
        case SVC_FIXED:
            ws = wMax;
            break;
        case SVC_LIMITED:
            ws = std::min(requested, wMax);
            break;
        case SVC_CONST_CREDIT:
            ws = std::min((long)(requested + creditConst), wMax);
            break;
        case SVC_LINEAR_CREDIT:
            ws = std::min((long)(requested * (1.0 + creditFactor)), wMax);
            break;
        case SVC_ELASTIC: {
            long sum = 0;
            for (int i = 0; i < numONUs; i++) sum += recentGrants[i];
            long allowed = (long)numONUs * wMax - (sum - recentGrants[onuId]);
            if (allowed < 0) allowed = 0;
            ws = std::min(requested, allowed);
            recentGrants[onuId] = ws;
            break;
        }
    }
    if (ws < 0) ws = 0;
    return ws;
}

void OLT::sendGrantTo(int onuId, long ws)
{
    Grant *g = new Grant("grant");
    g->setOnuId(onuId);
    g->setGrantBytes(ws);
    g->setByteLength(4);

    simtime_t txTime = SimTime((ws * 8.0) / ruRate);
    simtime_t earliestArrival = std::max(simTime() + rtt[onuId], channelBusyUntil + guardTime);
    simtime_t sendTime = earliestArrival - rtt[onuId];
    if (sendTime < simTime()) sendTime = simTime();
    channelBusyUntil = earliestArrival + txTime;

    grantSentTime[onuId] = sendTime;
    grantSentWs[onuId] = ws;

    sendDelayed(g, sendTime - simTime(), "toONU", onuId);
}

void OLT::handleRequest(Request *req)
{
    int onuId = req->getOnuId();

    simtime_t txTime = SimTime((grantSentWs[onuId] * 8.0) / ruRate);
    simtime_t measuredRtt = simTime() - grantSentTime[onuId] - txTime;
    if (measuredRtt > SIMTIME_ZERO) rtt[onuId] = measuredRtt;

    lastQueueBytes[onuId] = req->getQueueBytes();
    delete req;

    long ws = computeGrant(onuId, lastQueueBytes[onuId]);
    sendGrantTo(onuId, ws);
}

void OLT::handleMessage(cMessage *msg)
{
    if (Request *req = dynamic_cast<Request *>(msg)) {
        handleRequest(req);
    } else {
        // DataBurst or anything else the OLT doesn't need to process
        delete msg;
    }
}
