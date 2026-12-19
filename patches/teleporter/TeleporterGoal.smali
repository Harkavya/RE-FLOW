.class Lspaceware/monkey/flow/g/c/TeleporterGoal;
.super Lspaceware/monkey/flow/g/aj;
.source "TeleporterGoal.java"

# Rebuilt (RE-FLOW) goal for the Teleporter level ("Teleport to the village").
# Same shape as dz (Beta1) / es (Beta3): done once ej.K is set by the outro (ep).

# instance fields
.field final synthetic g:Lspaceware/monkey/flow/g/c/ej;


# direct methods
.method constructor <init>(Lspaceware/monkey/flow/g/c/ej;Lspaceware/monkey/flow/g/d;III)V
    .locals 0

    iput-object p1, p0, Lspaceware/monkey/flow/g/c/TeleporterGoal;->g:Lspaceware/monkey/flow/g/c/ej;

    invoke-direct {p0, p2, p3, p4, p5}, Lspaceware/monkey/flow/g/aj;-><init>(Lspaceware/monkey/flow/g/d;III)V

    return-void
.end method


# virtual methods
.method public a()Z
    .locals 1

    iget-object v0, p0, Lspaceware/monkey/flow/g/c/TeleporterGoal;->g:Lspaceware/monkey/flow/g/c/ej;

    invoke-static {v0}, Lspaceware/monkey/flow/g/c/ej;->d(Lspaceware/monkey/flow/g/c/ej;)Z

    move-result v0

    return v0
.end method
