#include "ONU.h"
#include <algorithm>

Define_Module(ONU);

void ONU::initialize()
{
    onuId = getIndex();
    rdRate = par("rdRate").doubleValue();
    ruRate = par("ruRate").doubleValue();
    bufferBytes = par("bufferBytes").intValue();
    offeredLoad = par("offeredLoad").doubleValue();
    paretoAlpha = par("paretoAlpha").doubleValue();
    minPkt = par("minPktSize").doubleValue();
    maxPkt = par("maxPktSize").doubleValue();
    numSubSources = par("numSubSources").intValue();

    double meanBurstPkts = paretoAlpha * 1.0 / (paretoAlpha - 1.0);
    double meanPktSz = (minPkt + maxPkt) / 2.0;
    meanOnDurationSec = meanBurstPkts * meanPktSz * 8.0 / rdRate;

    queueBytes = 0;
    delaySum = 0;
    delayCount = 0;
    queueAreaSum = 0;
    droppedBytes = 0;
    lastUpdateTime = simTime();

    double warmup = getSimulation()->getWarmupPeriod().dbl();
    statsStartTime = SimTime(warmup);

    traffic = new ParetoOnOffSource(paretoAlpha, rdRate, offeredLoad / numSubSources,
                                     minPkt, maxPkt, getRNG(0));

    subs.resize(numSubSources);
    for (int i = 0; i < numSubSources; i++) {
        subs[i].on = false;
        subs[i].pktsRemaining = 0;
        subs[i].timer = new cMessage("burstTimer");
        subs[i].timer->setKind(i);
        scheduleNextBurstEvent(i);
    }
}

bool ONU::statsActive()
{
    return simTime() >= statsStartTime;
}

void ONU::updateQueueArea()
{
    simtime_t now = simTime();
    if (statsActive()) {
        simtime_t from = std::max(lastUpdateTime, statsStartTime);
        if (now > from)
            queueAreaSum += queueBytes * (now - from).dbl();
    }
    lastUpdateTime = now;
}

void ONU::enqueuePacket(long size)      // adding a generated packet to the buffer
{
    updateQueueArea();
    if (queueBytes + size > bufferBytes) {
        if (statsActive()) droppedBytes += size;
        return;
    }
    PktInfo p;
    p.genTime = simTime();
    p.size = size;
    queue_.push_back(p);
    queueBytes += size;
}

void ONU::scheduleNextBurstEvent(int subIdx)
{
    SubStream &s = subs[subIdx];
    if (!s.on) {
        s.pktsRemaining = traffic->nextBurstPackets();
        s.on = true;
        scheduleAt(simTime(), s.timer);
    } else {
        if (s.pktsRemaining > 0) {
            double sz = traffic->nextPacketSize();
            enqueuePacket((long)sz);
            simtime_t interPktTime = SimTime((sz * 8.0) / rdRate);
            s.pktsRemaining--;
            if (s.pktsRemaining > 0) {
                scheduleAt(simTime() + interPktTime, s.timer);
            } else {
                s.on = false;
                simtime_t offDur = traffic->nextOffDuration(meanOnDurationSec);
                scheduleAt(simTime() + offDur, s.timer);
            }
        }
    }
}

void ONU::handleMessage(cMessage *msg)
{
    if (msg->isSelfMessage()) {
        int subIdx = msg->getKind();
        scheduleNextBurstEvent(subIdx);
        return;
    }

    Grant *g = check_and_cast<Grant *>(msg);
    long ws = g->getGrantBytes();
    delete g;

    updateQueueArea();

    long sent = 0;
    while (!queue_.empty() && sent + queue_.front().size <= ws) {
        PktInfo p = queue_.front();
        queue_.pop_front();
        queueBytes -= p.size;
        sent += p.size;
        if (statsActive()) {
            simtime_t delay = simTime() - p.genTime;
            delaySum += delay.dbl();
            delayCount++;
        }
    }

    if (sent > 0) {
        DataBurst *db = new DataBurst("data");
        db->setOnuId(onuId);
        db->setByteLength(sent);
        send(db, "toOLT");
    }

    Request *req = new Request("request");
    req->setOnuId(onuId);
    req->setQueueBytes(queueBytes);
    req->setByteLength(4);
    send(req, "toOLT");
}

void ONU::finish()
{
    updateQueueArea();
    double meanDelay = (delayCount > 0) ? (delaySum / delayCount) : 0.0;
    double statsDuration = (simTime() - statsStartTime).dbl();
    double avgQueue = (statsDuration > 0) ? (queueAreaSum / statsDuration) : 0.0;

    recordScalar("meanDelay", meanDelay);
    recordScalar("avgQueueBytes", avgQueue);
    recordScalar("droppedBytes", droppedBytes);
    recordScalar("offeredLoad", offeredLoad);

    delete traffic;
}
