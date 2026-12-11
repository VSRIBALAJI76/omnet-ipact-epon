packet Grant
{
    int onuId;
    long grantBytes;
}

packet Request
{
    int onuId;
    long queueBytes;
}

packet DataBurst
{
    int onuId;
}