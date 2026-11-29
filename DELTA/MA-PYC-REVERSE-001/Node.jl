# Structural CPython marshal 3.12 parser. No code objects constructed or executed.
using SHA
mutable struct MarshalNode
    data::Vector{UInt8}
    at::Int
    refs::Int
    nodes::Int
    code_nodes::Int
end
function readbyte(s::MarshalNode)
    s.at<=length(s.data)||error("unexpected EOF")
    b=s.data[s.at];s.at+=1;b
end
function skipbytes(s::MarshalNode,n::Int)
    0<=n<=length(s.data)-s.at+1||error("invalid byte count")
    s.at+=n
end
function i32(s::MarshalNode)
    u=UInt32(0)
    for i in 0:3;u|=UInt32(readbyte(s))<<(8*i);end
    Int(reinterpret(Int32,u))
end
function n32(s::MarshalNode)
    n=i32(s);0<=n<=length(s.data)||error("invalid count");n
end
function obj(s::MarshalNode,depth::Int=0)
    depth<=256||error("depth limit");s.nodes+=1;s.nodes<=100000||error("node limit")
    raw=readbyte(s);tag=Char(raw&0x7f);(raw&0x80)!=0&&(s.refs+=1)
    if tag in ('0','N','F','T','S','.')
        return tag
    elseif tag=='r'
        ref=i32(s);0<=ref<s.refs||error("invalid reference")
    elseif tag=='i';skipbytes(s,4)
    elseif tag=='I';skipbytes(s,8)
    elseif tag=='l';n=i32(s);skipbytes(s,2*abs(n))
    elseif tag=='g';skipbytes(s,8)
    elseif tag=='y';skipbytes(s,16)
    elseif tag=='f';skipbytes(s,Int(readbyte(s)))
    elseif tag=='x';skipbytes(s,Int(readbyte(s)));skipbytes(s,Int(readbyte(s)))
    elseif tag in ('s','t','u','a','A');skipbytes(s,n32(s))
    elseif tag in ('z','Z');skipbytes(s,Int(readbyte(s)))
    elseif tag in ('(',')','[','<','>')
        n=tag==')' ? Int(readbyte(s)) : n32(s)
        for _ in 1:n;obj(s,depth+1)=='0'&&error("null item");end
    elseif tag=='{'
        while obj(s,depth+1)!='0';obj(s,depth+1)=='0'&&error("null value");end
    elseif tag=='c'
        s.code_nodes+=1
        # CPython 3.12 marshal layout; five int32 scalars, eight objects, firstlineno, two objects.
        for _ in 1:5;i32(s);end
        for _ in 1:8;obj(s,depth+1)=='0'&&error("null code field");end
        i32(s)
        for _ in 1:2;obj(s,depth+1)=='0'&&error("null code field");end
    else
        error("unsupported marshal tag: $(repr(tag)) at byte $(s.at-1)")
    end
    tag
end
function validate(path::String)
    b=read(path);s=MarshalNode(b,1,0,0,0);root=obj(s)
    root=='c'||error("expected code envelope")
    s.at==length(b)+1||error("trailing bytes")
    return (bytes=length(b),objects=s.nodes,code_nodes=s.code_nodes,refs=s.refs,sha256=bytes2hex(sha256(b)))
end
function main(dir::String)
    files=reverse(sort(filter(f->endswith(f,".marshal"),readdir(dir))))
    length(files)==16||error("expected 16 payloads")
    println("file\tbytes\tobjects\tcode_nodes\trefs\tsha256")
    for f in files
        r=validate(joinpath(dir,f));println("$f\t$(r.bytes)\t$(r.objects)\t$(r.code_nodes)\t$(r.refs)\t$(r.sha256)")
    end
    println("PASS=16/16; decoded_code_objects=0; executed=0; source_reads=0; pyc_header_reads=0")
end
if abspath(PROGRAM_FILE)==@__FILE__
    length(ARGS)==1||error("usage: julia Node.jl marshal-only-directory")
    main(ARGS[1])
end
