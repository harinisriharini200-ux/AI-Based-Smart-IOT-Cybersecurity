FEATURES = ['packet_count','connection_count','failed_connections','duration','protocol','unique_dst_ports']
# failed_connections is observed TCP RST count, not proof of failed login.
def summarize(rows, duration):
    return [len(rows), sum(r[1] for r in rows), sum(r[2] for r in rows), duration, 6, len({r[0] for r in rows})]
