.class public Lspaceware/monkey/flow/song/Step1;
.super Lspaceware/monkey/flow/l/k;
.source "Step1.java"

# "Teleporter" (planet Beta2, The Uko teleport). Loaded by reflection through
# the l/u proxy in ah.n: Class.forName("spaceware.monkey.flow.song.Step1")
# .getConstructors()[0] - so this class has exactly one public constructor.

# direct methods
.method public constructor <init>(Lspaceware/monkey/flow/d/j;)V
    .locals 1

    invoke-direct {p0, p1}, Lspaceware/monkey/flow/l/k;-><init>(Lspaceware/monkey/flow/d/j;)V

    const-string v0, "Step1"

    iput-object v0, p0, Lspaceware/monkey/flow/song/Step1;->b:Ljava/lang/String;

    const-string v0, "Teleporter"

    iput-object v0, p0, Lspaceware/monkey/flow/song/Step1;->c:Ljava/lang/String;

    const/high16 v0, 0x43070000    # 135.0f

    iput v0, p0, Lspaceware/monkey/flow/song/Step1;->l:F

    return-void
.end method


# virtual methods
.method public a()V
    .locals 0

    invoke-static {p0}, Lspaceware/monkey/flow/l/Step1Chart;->a(Lspaceware/monkey/flow/l/k;)V

    return-void
.end method

.method public a(Lspaceware/monkey/flow/c/f;Lspaceware/monkey/flow/c/f;)Z
    .locals 3

    const/4 v0, 0x1

    invoke-virtual {p2}, Lspaceware/monkey/flow/c/f;->b()Ljava/lang/String;

    move-result-object v1

    sget-object v2, Lspaceware/monkey/flow/f/b;->r:Lspaceware/monkey/flow/f/t;

    invoke-virtual {v2}, Lspaceware/monkey/flow/f/t;->k()Ljava/lang/String;

    move-result-object v2

    invoke-virtual {v1, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_0

    invoke-virtual {p2}, Lspaceware/monkey/flow/c/f;->o()I

    move-result v1

    if-le v1, v0, :cond_0

    :goto_0
    return v0

    :cond_0
    const/4 v0, 0x0

    goto :goto_0
.end method
