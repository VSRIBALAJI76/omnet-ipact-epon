simple OLT
{
    parameters:
        double ruRate @unit(bps) = default(1Gbps);
        int wMax = default(15000);
        double guardTime @unit(s) = default(5us);
        double creditConst = default(2000);
        double creditFactor = default(0.2);
        string service = default("limited");
    gates:
        output toONU[];
        input fromONU[];
}

simple ONU
{
    parameters:
        double rdRate @unit(bps) = default(100Mbps);
        double ruRate @unit(bps) = default(1Gbps);
        int bufferBytes = default(10000000);
        double offeredLoad = default(0.5);
        double paretoAlpha = default(1.4);
        double minPktSize = default(64);
        double maxPktSize = default(1518);
        int numSubSources = default(16);
    gates:
        input fromOLT;
        output toOLT;
}

network Project5Network
{
    parameters:
        int numONUs = default(16);
    submodules:
        olt: OLT;
        onu[numONUs]: ONU;
    connections:
        for i=0..numONUs-1 {
            olt.toONU++ --> {delay = uniform(50us,100us);} --> onu[i].fromOLT;
            onu[i].toOLT --> {delay = uniform(50us,100us);} --> olt.fromONU++;
        }
}