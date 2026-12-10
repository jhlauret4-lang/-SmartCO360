"""Receipt encoding only; transport deliberately disabled until hardware qualification."""
def encode_ticket(lines):
    if len(lines)>100: raise ValueError('Too many lines')
    clean=[]
    for line in lines:
        if not isinstance(line,str) or len(line)>80 or any(ord(c)<32 or ord(c)==127 for c in line): raise ValueError('Invalid text')
        clean.append(line.encode('ascii','replace'))
    return b'\x1b@'+b'\n'.join(clean)+b'\n\n\n'
